"""Tests for Sprint 6 Day 39 Company API endpoints."""

import pytest
from fastapi import HTTPException
from fastapi.responses import FileResponse

from src.api.routers.companies import (
    get_company_bs,
    get_company_cashflow,
    get_company_pl,
    get_company_profile,
    get_company_ratios,
    get_company_tearsheet,
    list_companies,
)


def test_list_companies_returns_92_and_filters() -> None:
    all_cos = list_companies(sector=None, market_cap_category=None, search=None)
    assert len(all_cos) == 92

    it_cos = list_companies(sector="Information Technology", market_cap_category=None, search=None)
    assert len(it_cos) == 5
    assert all(c["broad_sector"] == "Information Technology" for c in it_cos)

    search_tcs = list_companies(sector=None, market_cap_category=None, search="TCS")
    assert any(c["id"] == "TCS" for c in search_tcs)


def test_get_company_profile_and_404() -> None:
    profile = get_company_profile("tcs", year=None)
    assert profile["id"] == "TCS"
    assert profile["broad_sector"] == "Information Technology"
    assert profile["latest_kpis"] is not None
    assert len(profile["pros_cons"]["pros"]) >= 1

    with pytest.raises(HTTPException) as exc:
        get_company_profile("INVALID_TICKER", year=None)
    assert exc.value.status_code == 404


def test_company_statements_and_year_filters() -> None:
    pl = get_company_pl("TCS", from_year="2020-01", to_year="2024-12")
    assert len(pl) == 5
    bs = get_company_bs("TCS", from_year="2022-01", to_year="2024-03")
    assert len(bs) == 3
    bs_with_sep = get_company_bs("TCS", from_year="2022-01", to_year="2024-12")
    assert len(bs_with_sep) == 4
    cf = get_company_cashflow("TCS", from_year="2022-01", to_year="2024-12")
    assert len(cf) == 3

    with pytest.raises(HTTPException) as exc:
        get_company_pl("TCS", from_year="2024", to_year=None)
    assert exc.value.status_code == 400


def test_company_ratios_and_tearsheet_download() -> None:
    ratios_all = get_company_ratios("TCS", year=None)
    assert len(ratios_all) >= 10

    ratios_2024 = get_company_ratios("TCS", year="2024")
    assert len(ratios_2024) == 1

    resp = get_company_tearsheet("TCS")
    assert isinstance(resp, FileResponse)
    assert resp.media_type == "application/pdf"
