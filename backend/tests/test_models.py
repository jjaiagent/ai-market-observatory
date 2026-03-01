import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from backend.models import Base, Stock, Portfolio, Position


def test_create_stock():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        stock = Stock(ticker="AAPL", name="Apple Inc", sector="Technology")
        session.add(stock)
        session.commit()
        result = session.query(Stock).filter_by(ticker="AAPL").first()
        assert result.name == "Apple Inc"
        assert result.sector == "Technology"


def test_create_portfolio_with_100k():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        p = Portfolio(name="retail_ai", cash_balance=100_000.0)
        session.add(p)
        session.commit()
        result = session.query(Portfolio).filter_by(name="retail_ai").first()
        assert result.cash_balance == 100_000.0
