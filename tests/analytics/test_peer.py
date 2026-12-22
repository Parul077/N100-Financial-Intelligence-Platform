import pandas as pd
import pytest

import src.analytics.peer as peer


def test_higher_is_better_percentile_ranking(monkeypatch):
    data = pd.DataFrame({
        "company_id": ["A", "B", "C", "D", "E"],
        "roe": [10, 20, 30, 40, 50],
        "broad_sector": ["IT"] * 5,
    })

    def fake_assign(data, config_path=None):
        result = data.copy()
        result["peer_group"] = "IT Services"
        return result

    monkeypatch.setattr(peer, "assign_peer_groups", fake_assign)

    # Use the actual metric column expected by the peer engine.
    data["return_on_equity_pct"] = data.pop("roe")

    result = peer.calculate_peer_percentiles(data)

    roe = result[result["metric"] == "return_on_equity_pct"]
    scores = roe.set_index("company_id")["percentile_rank"]

    assert scores["E"] == 100
    assert scores["A"] == 20


def test_lower_is_better_percentile_ranking(monkeypatch):
    data = pd.DataFrame({
        "company_id": ["A", "B", "C", "D", "E"],
        "debt_to_equity": [0.2, 0.5, 1.0, 2.0, 4.0],
    })

    def fake_assign(data, config_path=None):
        result = data.copy()
        result["peer_group"] = "IT Services"
        return result

    monkeypatch.setattr(peer, "assign_peer_groups", fake_assign)

    result = peer.calculate_peer_percentiles(data)

    debt = result[result["metric"] == "debt_to_equity"]
    scores = debt.set_index("company_id")["percentile_rank"]

    assert scores["A"] == 80
    assert scores["E"] == 0


def test_missing_values_are_excluded(monkeypatch):
    data = pd.DataFrame({
        "company_id": ["A", "B", "C", "D"],
        "return_on_equity_pct": [10, None, 30, 40],
    })

    def fake_assign(data, config_path=None):
        result = data.copy()
        result["peer_group"] = "IT Services"
        return result

    monkeypatch.setattr(peer, "assign_peer_groups", fake_assign)

    result = peer.calculate_peer_percentiles(data)

    roe = result[result["metric"] == "return_on_equity_pct"]

    assert "B" not in roe["company_id"].tolist()
    assert len(roe) == 3


def test_tied_values_receive_equal_percentiles(monkeypatch):
    data = pd.DataFrame({
        "company_id": ["A", "B", "C", "D"],
        "return_on_equity_pct": [10, 20, 20, 40],
    })

    def fake_assign(data, config_path=None):
        result = data.copy()
        result["peer_group"] = "IT Services"
        return result

    monkeypatch.setattr(peer, "assign_peer_groups", fake_assign)

    result = peer.calculate_peer_percentiles(data)

    roe = result[result["metric"] == "return_on_equity_pct"]
    scores = roe.set_index("company_id")["percentile_rank"]

    assert scores["B"] == scores["C"]


def test_peer_group_size_is_recorded(monkeypatch):
    data = pd.DataFrame({
        "company_id": ["A", "B", "C"],
        "return_on_equity_pct": [10, 20, 30],
    })

    def fake_assign(data, config_path=None):
        result = data.copy()
        result["peer_group"] = "IT Services"
        return result

    monkeypatch.setattr(peer, "assign_peer_groups", fake_assign)

    result = peer.calculate_peer_percentiles(data)

    assert set(result["peer_group_size"]) == {3}


def test_percentiles_are_between_zero_and_hundred(monkeypatch):
    data = pd.DataFrame({
        "company_id": ["A", "B", "C", "D"],
        "return_on_equity_pct": [5, 15, 25, 35],
        "debt_to_equity": [0.1, 0.5, 1.0, 2.0],
    })

    def fake_assign(data, config_path=None):
        result = data.copy()
        result["peer_group"] = "IT Services"
        return result

    monkeypatch.setattr(peer, "assign_peer_groups", fake_assign)

    result = peer.calculate_peer_percentiles(data)

    assert result["percentile_rank"].between(0, 100).all()
