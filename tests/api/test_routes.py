"""API route tests using FastAPI TestClient."""

import json
from unittest.mock import patch, MagicMock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Ensure all models register before Base.metadata.create_all
import sana.models  # noqa: F401
from sana.database import Base, get_db


@pytest.fixture()
def client():
    """Create a TestClient backed by an in-memory SQLite DB."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def _set_pragma(dbapi_conn, connection_record):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=engine)
    TestSession = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def _override_get_db():
        session = TestSession()
        try:
            yield session
        finally:
            session.close()

    # Build app without lifespan (avoids scheduler startup)
    app = FastAPI()

    from sana.api.routers import (
        dashboard,
        indicators,
        signals,
        strategies,
        tickers,
    )

    prefix = "/api/v1"
    app.include_router(tickers.router, prefix=prefix)
    app.include_router(indicators.router, prefix=prefix)
    app.include_router(strategies.router, prefix=prefix)
    app.include_router(signals.router, prefix=prefix)
    app.include_router(dashboard.router, prefix=prefix)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    app.dependency_overrides[get_db] = _override_get_db

    with TestClient(app) as c:
        yield c


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------

def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


# ---------------------------------------------------------------------------
# Tickers
# ---------------------------------------------------------------------------

def test_create_ticker(client):
    with patch("sana.api.routers.tickers.DataManager") as MockDM:
        mock_dm = MagicMock()
        mock_dm.search_tickers.return_value = []
        mock_dm.fetch_ticker_data.return_value = None
        MockDM.return_value = mock_dm

        resp = client.post("/api/v1/tickers", json={"symbol": "AAPL", "name": "Apple Inc"})
        assert resp.status_code == 201
        data = resp.json()
        assert data["symbol"] == "AAPL"
        assert data["is_active"] is True


def test_list_tickers(client):
    with patch("sana.api.routers.tickers.DataManager") as MockDM:
        mock_dm = MagicMock()
        mock_dm.search_tickers.return_value = []
        mock_dm.fetch_ticker_data.return_value = None
        MockDM.return_value = mock_dm

        client.post("/api/v1/tickers", json={"symbol": "MSFT"})
        resp = client.get("/api/v1/tickers")
        assert resp.status_code == 200
        symbols = [t["symbol"] for t in resp.json()]
        assert "MSFT" in symbols


def test_delete_ticker(client):
    with patch("sana.api.routers.tickers.DataManager") as MockDM:
        mock_dm = MagicMock()
        mock_dm.search_tickers.return_value = []
        mock_dm.fetch_ticker_data.return_value = None
        MockDM.return_value = mock_dm

        create_resp = client.post("/api/v1/tickers", json={"symbol": "GOOG"})
        ticker_id = create_resp.json()["id"]

        del_resp = client.delete(f"/api/v1/tickers/{ticker_id}")
        assert del_resp.status_code == 204

        # Ticker should now be inactive and not in active list
        list_resp = client.get("/api/v1/tickers")
        symbols = [t["symbol"] for t in list_resp.json()]
        assert "GOOG" not in symbols


# ---------------------------------------------------------------------------
# Indicators
# ---------------------------------------------------------------------------

def test_list_available_indicators(client):
    resp = client.get("/api/v1/indicators/available")
    assert resp.status_code == 200
    names = [i["name"] for i in resp.json()]
    assert "RSI" in names
    assert "SMA" in names


def test_create_indicator_config(client):
    resp = client.post("/api/v1/indicators", json={
        "indicator_name": "RSI",
        "params_json": '{"period": 14}',
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["indicator_name"] == "RSI"
    assert data["is_active"] is True


def test_create_indicator_config_bad_json(client):
    resp = client.post("/api/v1/indicators", json={
        "indicator_name": "RSI",
        "params_json": "NOT JSON",
    })
    assert resp.status_code == 422


# ---------------------------------------------------------------------------
# Strategies
# ---------------------------------------------------------------------------

def test_create_strategy(client):
    resp = client.post("/api/v1/strategies", json={
        "name": "RSI Reversal",
        "description": "Buy oversold, sell overbought",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "RSI Reversal"
    assert data["is_active"] is True


def _create_strategy(client) -> int:
    resp = client.post("/api/v1/strategies", json={"name": "Test Strat"})
    return resp.json()["id"]


def test_add_rule_valid(client):
    sid = _create_strategy(client)
    condition = json.dumps({
        "indicator_config_id": "1",
        "field": "rsi",
        "operator": "lt",
        "value": 30,
    })
    resp = client.post(f"/api/v1/strategies/{sid}/rules", json={
        "rule_type": "entry_long",
        "condition_json": condition,
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["rule_type"] == "entry_long"
    assert data["strategy_id"] == sid


def test_add_rule_invalid_operator(client):
    sid = _create_strategy(client)
    condition = json.dumps({
        "indicator_config_id": "1",
        "field": "rsi",
        "operator": "INVALID",
        "value": 30,
    })
    resp = client.post(f"/api/v1/strategies/{sid}/rules", json={
        "rule_type": "entry_long",
        "condition_json": condition,
    })
    assert resp.status_code == 422


def test_add_rule_invalid_json(client):
    sid = _create_strategy(client)
    resp = client.post(f"/api/v1/strategies/{sid}/rules", json={
        "rule_type": "entry_long",
        "condition_json": "not-json{{",
    })
    assert resp.status_code == 422


# ---------------------------------------------------------------------------
# Signals
# ---------------------------------------------------------------------------

def test_list_signals_empty(client):
    resp = client.get("/api/v1/signals")
    assert resp.status_code == 200
    data = resp.json()
    assert data["items"] == []
    assert data["total"] == 0


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------

def test_dashboard_summary_shape(client):
    resp = client.get("/api/v1/dashboard/summary")
    assert resp.status_code == 200
    data = resp.json()
    expected_keys = {
        "active_tickers",
        "total_data_points",
        "active_data_sources",
        "active_strategies",
        "open_signals",
        "bullish_signals",
        "bearish_signals",
        "last_update",
    }
    assert expected_keys == set(data.keys())
