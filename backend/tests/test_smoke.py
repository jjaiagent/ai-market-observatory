"""
Smoke test: runs the full pipeline against a mock OpenAI + mock yfinance
and verifies data flows from analysis → trades → snapshots → API.
"""
import pytest
from datetime import date
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient

from backend.models import Base, Portfolio, DailyRun, Analysis, Snapshot


@pytest.fixture
def full_stack(mocker):
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)

    mocker.patch("backend.main.engine", engine)
    mocker.patch("backend.database.engine", engine)
    mocker.patch("backend.main.SessionLocal", lambda: Session(engine))
    mocker.patch("backend.database.SessionLocal", lambda: Session(engine))

    mocker.patch("backend.runner.get_top_20_by_volume", return_value=["AAPL", "MSFT"])
    mocker.patch("backend.runner.get_stock_data", side_effect=lambda ticker: {
        "ticker": ticker, "price": 150.0, "trend_30d": 5.0,
        "rsi": 55.0, "vol_ratio": 1.2, "sector": "Technology", "name": ticker
    })
    mocker.patch("backend.runner.get_news_headlines", return_value=["h1", "h2", "h3"])
    mocker.patch("backend.runner.get_macro_context", return_value={"description": "VIX: 18"})
    mocker.patch("backend.runner.analyze_retail", return_value={
        "signal": "BUY", "confidence": 80, "reasoning": "Good", "key_risks": None, "raw_response": ""
    })
    mocker.patch("backend.runner.analyze_institutional", return_value={
        "signal": "SELL", "confidence": 65, "reasoning": "Risky", "key_risks": "Fed", "raw_response": ""
    })
    mocker.patch("backend.runner.get_spy_price", return_value=500.0)
    mocker.patch("backend.runner.get_sector_performance", return_value=3.5)

    with Session(engine) as session:
        for name in ["retail_ai", "institutional_ai", "spy", "random", "momentum"]:
            session.add(Portfolio(name=name, cash_balance=100_000.0))
        session.commit()

    from backend.runner import run_daily_pipeline
    run_daily_pipeline(engine)

    from backend.main import app
    return TestClient(app), engine


def test_pipeline_then_api_signals(full_stack):
    client, engine = full_stack
    response = client.get("/api/signals/latest")
    assert response.status_code == 200
    data = response.json()
    assert len(data["signals"]) == 2
    tickers = [s["ticker"] for s in data["signals"]]
    assert "AAPL" in tickers
    # Retail=BUY, Institutional=SELL → divergent
    aapl = next(s for s in data["signals"] if s["ticker"] == "AAPL")
    assert aapl["divergent"] is True


def test_pipeline_then_divergence_api(full_stack):
    client, engine = full_stack
    response = client.get("/api/divergence")
    assert response.status_code == 200
    data = response.json()
    assert len(data["divergences"]) == 2  # AAPL and MSFT both diverged


def test_pipeline_creates_snapshots(full_stack):
    client, engine = full_stack
    with Session(engine) as session:
        snapshots = session.query(Snapshot).all()
        assert len(snapshots) >= 2  # at least retail_ai and institutional_ai
