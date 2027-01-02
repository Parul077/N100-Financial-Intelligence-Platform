"""Tests for Sprint 6 Day 40 endpoints & OpenAPI/Postman exports."""

import json

import pytest
from fastapi import HTTPException

from src.api.export_docs import DEFAULT_OPENAPI_PATH, DEFAULT_POSTMAN_PATH
from src.api.main import app
from src.api.routers.documents import get_company_documents
from src.api.routers.peers import compare_company_peers, get_peer_group
from src.api.routers.portfolio import get_portfolio_stats
from src.api.routers.screener import screen_companies
from src.api.routers.sectors import get_sector_companies, list_sectors
from src.api.routers.valuation import get_market_cap_history


def test_screener_endpoint_filters_and_400() -> None:
    res = screen_companies(min_roe=15.0, max_de=1.0, min_fcf=0.0, sector=None, min_rev_cagr_5yr=None, min_pat_cagr_5yr=None, max_pe=None)
    assert len(res) >= 10
    assert all(r["return_on_equity_pct"] >= 15.0 for r in res)

    with pytest.raises(HTTPException) as exc:
        screen_companies(min_roe=None, max_de=-1.0, min_fcf=None, sector=None, min_rev_cagr_5yr=None, min_pat_cagr_5yr=None, max_pe=None)
    assert exc.value.status_code == 400


def test_sectors_and_sector_companies() -> None:
    sectors = list_sectors()
    assert len(sectors) == 10
    assert sum(s["company_count"] for s in sectors) == 92

    it_cos = get_sector_companies("Information Technology", year=None)
    assert len(it_cos) == 5

    with pytest.raises(HTTPException) as exc:
        get_sector_companies("UNKNOWN_SECTOR", year=None)
    assert exc.value.status_code == 404


def test_peers_and_radar_compare() -> None:
    grp = get_peer_group("IT Services", year=None)
    assert grp["company_count"] == 5

    cmp_data = compare_company_peers("TCS", year=None)
    assert cmp_data["company_id"] == "TCS"
    assert len(cmp_data["axes"]) == 8

    with pytest.raises(HTTPException) as exc:
        get_peer_group("NON_EXISTENT_GROUP", year=None)
    assert exc.value.status_code == 404


def test_market_cap_portfolio_stats_and_documents() -> None:
    mc = get_market_cap_history("TCS", from_year=2019, to_year=2024)
    assert len(mc["history"]) == 6
    assert "SIMULATED" in mc["data_status"]

    stats = get_portfolio_stats()
    assert len(stats) == 10

    docs = get_company_documents("TCS", from_year=None, to_year=None)
    assert docs["document_count"] >= 10
    assert all(isinstance(d["is_url_valid"], bool) for d in docs["documents"])


def test_openapi_has_all_16_endpoints_and_exports_exist() -> None:
    spec = app.openapi()
    assert len(spec["paths"]) == 16
    assert DEFAULT_OPENAPI_PATH.exists()
    assert DEFAULT_POSTMAN_PATH.exists()
    openapi_data = json.loads(DEFAULT_OPENAPI_PATH.read_text(encoding="utf-8"))
    postman_data = json.loads(DEFAULT_POSTMAN_PATH.read_text(encoding="utf-8"))
    assert len(openapi_data["paths"]) == 16
    assert len(postman_data["item"]) == 16
