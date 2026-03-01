from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Float, DateTime, Date,
    Text, ForeignKey, Enum as SAEnum
)
from sqlalchemy.orm import DeclarativeBase, relationship
import enum


class Base(DeclarativeBase):
    pass


class SignalEnum(str, enum.Enum):
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"


class ModeEnum(str, enum.Enum):
    RETAIL = "retail"
    INSTITUTIONAL = "institutional"


class Stock(Base):
    __tablename__ = "stocks"
    id = Column(Integer, primary_key=True)
    ticker = Column(String(10), unique=True, nullable=False, index=True)
    name = Column(String(200), nullable=False)
    sector = Column(String(100), nullable=False, default="Unknown")


class DailyRun(Base):
    __tablename__ = "daily_runs"
    id = Column(Integer, primary_key=True)
    run_date = Column(Date, nullable=False, index=True)
    tickers_analyzed = Column(Text, default="")  # comma-separated
    status = Column(String(20), default="pending")  # pending|running|complete|failed
    error_msg = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class Analysis(Base):
    __tablename__ = "analyses"
    id = Column(Integer, primary_key=True)
    run_id = Column(Integer, ForeignKey("daily_runs.id"), nullable=False)
    ticker = Column(String(10), nullable=False, index=True)
    mode = Column(SAEnum(ModeEnum), nullable=False)
    signal = Column(SAEnum(SignalEnum), nullable=False)
    confidence = Column(Integer, nullable=False)  # 0-100
    reasoning = Column(Text, nullable=False)
    key_risks = Column(Text, nullable=True)
    raw_response = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class Portfolio(Base):
    __tablename__ = "portfolios"
    id = Column(Integer, primary_key=True)
    name = Column(String(50), unique=True, nullable=False)  # retail_ai|institutional_ai|spy|random|momentum
    cash_balance = Column(Float, nullable=False, default=100_000.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    positions = relationship("Position", back_populates="portfolio")
    trades = relationship("Trade", back_populates="portfolio")
    snapshots = relationship("Snapshot", back_populates="portfolio")


class Position(Base):
    __tablename__ = "positions"
    id = Column(Integer, primary_key=True)
    portfolio_id = Column(Integer, ForeignKey("portfolios.id"), nullable=False)
    ticker = Column(String(10), nullable=False, index=True)
    shares = Column(Float, nullable=False, default=0.0)
    avg_cost = Column(Float, nullable=False, default=0.0)
    portfolio = relationship("Portfolio", back_populates="positions")


class Trade(Base):
    __tablename__ = "trades"
    id = Column(Integer, primary_key=True)
    portfolio_id = Column(Integer, ForeignKey("portfolios.id"), nullable=False)
    ticker = Column(String(10), nullable=False)
    action = Column(String(10), nullable=False)  # BUY|SELL|HOLD
    price = Column(Float, nullable=False)
    shares = Column(Float, nullable=False)
    value = Column(Float, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)
    portfolio = relationship("Portfolio", back_populates="trades")


class Snapshot(Base):
    __tablename__ = "snapshots"
    id = Column(Integer, primary_key=True)
    portfolio_id = Column(Integer, ForeignKey("portfolios.id"), nullable=False)
    date = Column(Date, nullable=False)
    total_value = Column(Float, nullable=False)
    portfolio = relationship("Portfolio", back_populates="snapshots")
