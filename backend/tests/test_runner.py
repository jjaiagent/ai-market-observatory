import pytest
from datetime import date
from unittest.mock import MagicMock, patch
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from backend.models import Base, Portfolio, DailyRun, Analysis
from backend.runner import run_daily_pipeline


@pytest.fixture
def db_engine():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    return engine


def test_run_daily_pipeline_creates_run_record(db_engine, mocker):
    mocker.patch("backend.runner.get_top_20_by_volume", return_value=["AAPL", "MSFT"])
    mocker.patch("backend.runner.get_stock_data", return_value={
        "ticker": "AAPL", "price": 150.0, "trend_30d": 5.0,
        "rsi": 55.0, "vol_ratio": 1.2, "sector": "Technology", "name": "Apple"
    })
    mocker.patch("backend.runner.get_news_headlines", return_value=["h1", "h2", "h3"])
    mocker.patch("backend.runner.get_macro_context", return_value={"description": "VIX: 18"})
    mocker.patch("backend.runner.analyze_retail", return_value={
        "signal": "BUY", "confidence": 75, "reasoning": "Looks good", "key_risks": None, "raw_response": ""
    })
    mocker.patch("backend.runner.analyze_institutional", return_value={
        "signal": "HOLD", "confidence": 55, "reasoning": "Mixed", "key_risks": "Volatility", "raw_response": ""
    })
    mocker.patch("backend.runner.get_spy_price", return_value=500.0)
    mocker.patch("backend.runner.get_sector_performance", return_value=3.5)

    with Session(db_engine) as session:
        for name in ["retail_ai", "institutional_ai", "spy", "random", "momentum"]:
            session.add(Portfolio(name=name, cash_balance=100_000.0))
        session.commit()

    run_daily_pipeline(db_engine)

    with Session(db_engine) as session:
        runs = session.query(DailyRun).all()
        assert len(runs) == 1
        assert runs[0].status == "complete"
        analyses = session.query(Analysis).all()
        assert len(analyses) == 4  # 2 tickers x 2 modes
