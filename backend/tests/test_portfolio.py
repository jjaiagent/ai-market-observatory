import pytest
from datetime import date
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from backend.models import Base, Portfolio, Position, Trade, Snapshot
from backend.portfolio import execute_trade, take_snapshot, get_portfolio_summary


@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add(Portfolio(name="retail_ai", cash_balance=100_000.0))
        session.commit()
        yield session


def test_buy_creates_position(db_session):
    portfolio = db_session.query(Portfolio).filter_by(name="retail_ai").first()
    execute_trade(db_session, portfolio, "AAPL", "BUY", price=150.0, confidence=80)
    db_session.commit()

    position = db_session.query(Position).filter_by(
        portfolio_id=portfolio.id, ticker="AAPL"
    ).first()
    assert position is not None
    assert position.shares > 0
    # position_value = 100_000 * (80/100) * 0.10 = 8_000
    expected_shares = round(8_000 / 150.0, 4)
    assert abs(position.shares - expected_shares) < 0.01


def test_buy_reduces_cash(db_session):
    portfolio = db_session.query(Portfolio).filter_by(name="retail_ai").first()
    execute_trade(db_session, portfolio, "AAPL", "BUY", price=150.0, confidence=80)
    db_session.commit()

    portfolio = db_session.query(Portfolio).filter_by(name="retail_ai").first()
    assert portfolio.cash_balance < 100_000.0


def test_hold_creates_no_trade(db_session):
    portfolio = db_session.query(Portfolio).filter_by(name="retail_ai").first()
    execute_trade(db_session, portfolio, "AAPL", "HOLD", price=150.0, confidence=50)
    db_session.commit()

    trades = db_session.query(Trade).filter_by(portfolio_id=portfolio.id).all()
    assert len(trades) == 0


def test_take_snapshot(db_session):
    portfolio = db_session.query(Portfolio).filter_by(name="retail_ai").first()
    take_snapshot(db_session, portfolio, date.today(), {"AAPL": 155.0})
    db_session.commit()

    snapshot = db_session.query(Snapshot).filter_by(portfolio_id=portfolio.id).first()
    assert snapshot is not None
    assert snapshot.total_value > 0
