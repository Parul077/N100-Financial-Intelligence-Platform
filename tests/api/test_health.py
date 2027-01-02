"""Tests for FastAPI health and OpenAPI scaffold (Sprint 6 — Day 38)."""

from src.api.main import app
from src.api.routers.health import get_health


def test_health_returns_ok_and_all_table_counts() -> None:
    body = get_health()
    assert body["status"] == "ok"
    assert body["uptime_seconds"] >= 0
    assert body["version"] == "1.0.0"
    counts = body["db_row_counts"]
    assert counts["companies"] == 92
    assert counts["financial_ratios"] >= 1100
    for tbl in [
        "companies",
        "profitandloss",
        "balancesheet",
        "cashflow",
        "analysis",
        "documents",
        "prosandcons",
        "sectors",
        "stock_prices",
        "market_cap",
        "financial_ratios",
        "peer_groups",
    ]:
        assert tbl in counts


def test_openapi_schema_and_middleware_registered() -> None:
    spec = app.openapi()
    assert spec["info"]["title"] == "Nifty 100 Financial Intelligence API"
    assert "/api/v1/health" in spec["paths"]
    route_paths = {getattr(r, "path", "") for r in app.routes}
    assert "/docs" in route_paths
    assert "/openapi.json" in route_paths
