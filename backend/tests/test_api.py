import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from datetime import date
from backend.models import Base, Portfolio, Analysis, DailyRun, Snapshot, ModeEnum


@pytest.fixture
def client_with_db(mocker):
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        for name in ["retail_ai", "institutional_ai", "spy", "random", "momentum"]:
            session.add(Portfolio(name=name, cash_balance=95_000.0))
        run = DailyRun(run_date=date.today(), status="complete", tickers_analyzed="AAPL,MSFT")
        session.add(run)
        session.commit()
        run_id = run.id

        for ticker in ["AAPL", "MSFT"]:
            for mode in [ModeEnum.RETAIL, ModeEnum.INSTITUTIONAL]:
                session.add(Analysis(
                    run_id=run_id, ticker=ticker, mode=mode,
                    signal="BUY", confidence=75,
                    reasoning="Looks good", key_risks="Volatility"
                ))

        for name in ["retail_ai", "institutional_ai", "spy", "random", "momentum"]:
            p = session.query(Portfolio).filter_by(name=name).first()
            session.add(Snapshot(portfolio_id=p.id, date=date.today(), total_value=102_000.0))
        session.commit()

    mocker.patch("backend.main.engine", engine)
    mocker.patch("backend.main.SessionLocal", lambda: Session(engine))

    from backend.main import app
    return TestClient(app)


def test_signals_latest(client_with_db):
    response = client_with_db.get("/api/signals/latest")
    assert response.status_code == 200
    data = response.json()
    assert "signals" in data
    assert len(data["signals"]) > 0


def test_portfolio_comparison(client_with_db):
    response = client_with_db.get("/api/portfolio/comparison")
    assert response.status_code == 200
    data = response.json()
    assert "portfolios" in data
    assert len(data["portfolios"]) == 5


def test_divergence_endpoint(client_with_db):
    response = client_with_db.get("/api/divergence")
    assert response.status_code == 200
    data = response.json()
    assert "divergences" in data
