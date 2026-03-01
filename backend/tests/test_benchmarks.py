import pytest
import random
from datetime import date
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from backend.models import Base, Portfolio, Position, Trade, Snapshot
from backend.benchmarks import update_spy, update_random, update_momentum


@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        for name in ["spy", "random", "momentum"]:
            session.add(Portfolio(name=name, cash_balance=100_000.0))
        session.commit()
        yield session


def test_spy_buys_on_day_one(db_session):
    update_spy(db_session, date.today(), spy_price=500.0)
    db_session.commit()
    spy_portfolio = db_session.query(Portfolio).filter_by(name="spy").first()
    pos = db_session.query(Position).filter_by(
        portfolio_id=spy_portfolio.id, ticker="SPY"
    ).first()
    assert pos is not None
    assert pos.shares > 0


def test_spy_does_not_buy_twice(db_session):
    update_spy(db_session, date.today(), spy_price=500.0)
    db_session.commit()
    update_spy(db_session, date.today(), spy_price=505.0)
    db_session.commit()

    spy_portfolio = db_session.query(Portfolio).filter_by(name="spy").first()
    trades = db_session.query(Trade).filter_by(
        portfolio_id=spy_portfolio.id, ticker="SPY"
    ).all()
    assert len(trades) == 1


def test_random_makes_one_trade_per_ticker(db_session):
    prices = {"AAPL": 150.0, "MSFT": 300.0, "NVDA": 800.0}
    random.seed(42)
    update_random(db_session, date.today(), prices)
    db_session.commit()

    random_portfolio = db_session.query(Portfolio).filter_by(name="random").first()
    trades = db_session.query(Trade).filter_by(portfolio_id=random_portfolio.id).all()
    # Should have at most len(prices) trades (HOLDs create none)
    assert len(trades) <= len(prices)
