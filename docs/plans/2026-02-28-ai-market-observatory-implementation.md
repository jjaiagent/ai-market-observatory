# AI Market Observatory — Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a paper-trading experiment platform that runs two daily AI analyses (Retail AI vs Institutional AI) on the top 20 S&P 500 stocks, tracks virtual portfolio performance against benchmarks, and surfaces divergence between the two AI agents.

**Architecture:** Python (FastAPI + SQLAlchemy + APScheduler) backend with a SQLite database runs a daily pipeline after market close. A React/Vite frontend reads from the REST API to display signals, portfolio performance, and divergence events.

**Tech Stack:** Python 3.11, FastAPI, SQLAlchemy 2, yfinance, openai (GPT-4o), APScheduler, pytest, React 18, Vite, TypeScript, Recharts, Tailwind CSS

---

## Task 1: Project Scaffolding

**Files:**
- Create: `backend/requirements.txt`
- Create: `backend/.env.example`
- Create: `.gitignore`
- Create: `backend/config.py`

### Step 1: Create directory structure

```bash
cd /Users/jjmacbookpro/Documents/ai-market-observatory
mkdir -p backend/tests frontend
```

### Step 2: Write `backend/requirements.txt`

```
fastapi==0.115.0
uvicorn[standard]==0.30.0
sqlalchemy==2.0.36
yfinance==0.2.48
openai==1.55.0
pandas==2.2.3
python-dotenv==1.0.1
apscheduler==3.10.4
requests==2.32.3
pytest==8.3.3
pytest-mock==3.14.0
httpx==0.27.2
```

### Step 3: Write `backend/.env.example`

```
OPENAI_API_KEY=sk-...
DATABASE_URL=sqlite:///./database.db
DAILY_RUN_HOUR=16
DAILY_RUN_MINUTE=15
```

### Step 4: Write `.gitignore`

```
backend/database.db
backend/.env
__pycache__/
*.pyc
.pytest_cache/
node_modules/
frontend/dist/
.DS_Store
```

### Step 5: Write `backend/config.py`

```python
import os
from dotenv import load_dotenv

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./database.db")
DAILY_RUN_HOUR = int(os.getenv("DAILY_RUN_HOUR", "16"))
DAILY_RUN_MINUTE = int(os.getenv("DAILY_RUN_MINUTE", "15"))
VIRTUAL_PORTFOLIO_START = 100_000.0
MAX_POSITION_FRACTION = 0.10
```

### Step 6: Install dependencies

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Expected: all packages install without errors.

### Step 7: Commit

```bash
cd /Users/jjmacbookpro/Documents/ai-market-observatory
git add backend/requirements.txt backend/.env.example backend/config.py .gitignore
git commit -m "feat: project scaffolding and config"
```

---

## Task 2: Database Models

**Files:**
- Create: `backend/models.py`
- Create: `backend/database.py`
- Create: `backend/tests/test_models.py`

### Step 1: Write failing test `backend/tests/test_models.py`

```python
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
```

### Step 2: Run test to verify it fails

```bash
cd /Users/jjmacbookpro/Documents/ai-market-observatory
source backend/venv/bin/activate
cd backend
python -m pytest tests/test_models.py -v
```

Expected: `ImportError: cannot import name 'Base'` or `ModuleNotFoundError`

### Step 3: Write `backend/models.py`

```python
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
```

### Step 4: Write `backend/database.py`

```python
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from backend.config import DATABASE_URL, VIRTUAL_PORTFOLIO_START
from backend.models import Base, Portfolio

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


PORTFOLIO_NAMES = ["retail_ai", "institutional_ai", "spy", "random", "momentum"]


def init_db():
    Base.metadata.create_all(engine)
    with SessionLocal() as session:
        for name in PORTFOLIO_NAMES:
            existing = session.query(Portfolio).filter_by(name=name).first()
            if not existing:
                session.add(Portfolio(name=name, cash_balance=VIRTUAL_PORTFOLIO_START))
        session.commit()
```

### Step 5: Run tests to verify they pass

```bash
python -m pytest tests/test_models.py -v
```

Expected: `2 passed`

### Step 6: Commit

```bash
git add backend/models.py backend/database.py backend/tests/test_models.py
git commit -m "feat: database models and initialization"
```

---

## Task 3: Data Fetcher — Universe + Price/Technical Data

**Files:**
- Create: `backend/data_fetcher.py`
- Create: `backend/tests/test_data_fetcher.py`

### Step 1: Write failing tests `backend/tests/test_data_fetcher.py`

```python
import pytest
import pandas as pd
from unittest.mock import patch, MagicMock
from backend.data_fetcher import (
    get_top_20_by_volume,
    get_stock_data,
    compute_rsi,
)


def test_compute_rsi_returns_float():
    import numpy as np
    prices = pd.Series([
        100, 102, 101, 103, 105, 104, 106, 107, 105,
        108, 110, 109, 111, 112, 110, 113
    ], dtype=float)
    rsi = compute_rsi(prices)
    assert isinstance(rsi, float)
    assert 0 <= rsi <= 100


def test_get_stock_data_returns_expected_keys(mocker):
    mock_ticker = MagicMock()
    mock_hist = pd.DataFrame({
        "Close": [150.0] * 35,
        "Volume": [1_000_000] * 35,
    })
    mock_ticker.history.return_value = mock_hist
    mock_ticker.info = {"shortName": "Apple Inc", "sector": "Technology"}
    mocker.patch("backend.data_fetcher.yf.Ticker", return_value=mock_ticker)

    result = get_stock_data("AAPL")
    assert "ticker" in result
    assert "price" in result
    assert "trend_30d" in result
    assert "rsi" in result
    assert "vol_ratio" in result
    assert "sector" in result


def test_get_top_20_returns_list_of_tickers(mocker):
    mock_tickers = [f"TICKER{i}" for i in range(25)]
    mock_volumes = {t: (25 - i) * 1_000_000 for i, t in enumerate(mock_tickers)}

    mocker.patch(
        "backend.data_fetcher._get_sp500_tickers",
        return_value=mock_tickers[:25]
    )
    mocker.patch(
        "backend.data_fetcher._get_volumes",
        return_value=mock_volumes
    )

    result = get_top_20_by_volume()
    assert len(result) == 20
    assert result[0] == "TICKER0"  # highest volume first
```

### Step 2: Run tests to verify they fail

```bash
python -m pytest tests/test_data_fetcher.py -v
```

Expected: `ImportError: cannot import name 'get_top_20_by_volume'`

### Step 3: Write `backend/data_fetcher.py` (Part 1 — universe + price)

```python
import yfinance as yf
import pandas as pd
import requests
from datetime import date, timedelta
from typing import Optional


# ── S&P 500 Universe ────────────────────────────────────────────────────────

def _get_sp500_tickers() -> list[str]:
    """Scrape S&P 500 tickers from Wikipedia."""
    tables = pd.read_html(
        "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
    )
    df = tables[0]
    return df["Symbol"].str.replace(".", "-", regex=False).tolist()


def _get_volumes(tickers: list[str]) -> dict[str, float]:
    """Return {ticker: today_volume} for a list of tickers."""
    volumes = {}
    batch = yf.download(
        tickers, period="2d", interval="1d",
        auto_adjust=True, progress=False, threads=True
    )
    if "Volume" in batch.columns:
        for t in tickers:
            try:
                vol = float(batch["Volume"][t].iloc[-1])
                volumes[t] = vol if not pd.isna(vol) else 0.0
            except (KeyError, IndexError):
                volumes[t] = 0.0
    return volumes


def get_top_20_by_volume() -> list[str]:
    """Return the top 20 S&P 500 tickers by today's volume."""
    tickers = _get_sp500_tickers()
    volumes = _get_volumes(tickers)
    sorted_tickers = sorted(volumes.items(), key=lambda x: x[1], reverse=True)
    return [t for t, _ in sorted_tickers[:20]]


# ── Price + Technical Data ───────────────────────────────────────────────────

def compute_rsi(prices: pd.Series, period: int = 14) -> float:
    """Compute RSI from a price series."""
    delta = prices.diff()
    gain = delta.clip(lower=0).rolling(window=period).mean()
    loss = (-delta.clip(upper=0)).rolling(window=period).mean()
    rs = gain / loss
    rsi = 100 - (100 / (1 + rs))
    value = rsi.iloc[-1]
    if pd.isna(value):
        return 50.0
    return round(float(value), 1)


def get_stock_data(ticker: str) -> dict:
    """
    Fetch OHLCV + technicals for a single ticker.

    Returns:
        {ticker, price, trend_30d, rsi, vol_ratio, sector, name}
    """
    t = yf.Ticker(ticker)
    hist = t.history(period="35d", interval="1d", auto_adjust=True)

    if hist.empty or len(hist) < 2:
        return {
            "ticker": ticker,
            "price": 0.0,
            "trend_30d": 0.0,
            "rsi": 50.0,
            "vol_ratio": 1.0,
            "sector": "Unknown",
            "name": ticker,
        }

    price = float(hist["Close"].iloc[-1])
    price_30d_ago = float(hist["Close"].iloc[0])
    trend_30d = round((price - price_30d_ago) / price_30d_ago * 100, 2)
    rsi = compute_rsi(hist["Close"])

    avg_vol = float(hist["Volume"].iloc[:-1].mean())
    today_vol = float(hist["Volume"].iloc[-1])
    vol_ratio = round(today_vol / avg_vol, 2) if avg_vol > 0 else 1.0

    info = t.info or {}
    sector = info.get("sector", "Unknown")
    name = info.get("shortName", ticker)

    return {
        "ticker": ticker,
        "price": round(price, 2),
        "trend_30d": trend_30d,
        "rsi": rsi,
        "vol_ratio": vol_ratio,
        "sector": sector,
        "name": name,
    }
```

### Step 4: Run tests to verify they pass

```bash
python -m pytest tests/test_data_fetcher.py -v
```

Expected: `3 passed`

### Step 5: Commit

```bash
git add backend/data_fetcher.py backend/tests/test_data_fetcher.py
git commit -m "feat: data fetcher - S&P 500 universe and price/technical data"
```

---

## Task 4: Data Fetcher — News + Macro Context

**Files:**
- Modify: `backend/data_fetcher.py`
- Modify: `backend/tests/test_data_fetcher.py`

### Step 1: Add failing tests (append to `test_data_fetcher.py`)

```python
from backend.data_fetcher import get_news_headlines, get_macro_context


def test_get_news_returns_list_of_strings(mocker):
    mock_ticker = MagicMock()
    mock_ticker.news = [
        {"title": "Apple reports record earnings"},
        {"title": "Apple launches new iPhone"},
        {"title": "Apple acquires startup"},
        {"title": "Fourth headline"},
    ]
    mocker.patch("backend.data_fetcher.yf.Ticker", return_value=mock_ticker)

    headlines = get_news_headlines("AAPL", max_headlines=3)
    assert len(headlines) == 3
    assert all(isinstance(h, str) for h in headlines)


def test_get_macro_context_returns_dict(mocker):
    mock_download = mocker.patch("backend.data_fetcher.yf.download")
    mock_download.return_value = pd.DataFrame({
        "Close": {"^TNX": 4.25, "^VIX": 18.5}
    })
    ctx = get_macro_context()
    assert "description" in ctx
    assert isinstance(ctx["description"], str)
```

### Step 2: Run tests to verify they fail

```bash
python -m pytest tests/test_data_fetcher.py::test_get_news_returns_list_of_strings tests/test_data_fetcher.py::test_get_macro_context_returns_dict -v
```

Expected: `ImportError`

### Step 3: Append to `backend/data_fetcher.py`

```python
# ── News Headlines ───────────────────────────────────────────────────────────

def get_news_headlines(ticker: str, max_headlines: int = 3) -> list[str]:
    """Return up to max_headlines news titles for a ticker via yfinance."""
    t = yf.Ticker(ticker)
    news = t.news or []
    headlines = []
    for item in news[:max_headlines]:
        title = item.get("title", "")
        if title:
            headlines.append(title)
    while len(headlines) < max_headlines:
        headlines.append("No recent news")
    return headlines[:max_headlines]


# ── Macro Context ────────────────────────────────────────────────────────────

def get_macro_context() -> dict:
    """
    Fetch macro indicators: 10Y Treasury yield and VIX.
    Returns a dict with a human-readable 'description' key.
    """
    try:
        data = yf.download(
            ["^TNX", "^VIX"], period="2d", interval="1d",
            auto_adjust=True, progress=False
        )
        close = data["Close"].iloc[-1]
        tnx = round(float(close.get("^TNX", 4.25)), 2)
        vix = round(float(close.get("^VIX", 20.0)), 1)
    except Exception:
        tnx, vix = 4.25, 20.0

    risk_label = "elevated" if vix > 25 else ("low" if vix < 15 else "moderate")
    description = (
        f"10-year Treasury yield: {tnx}%. "
        f"VIX (fear index): {vix} ({risk_label} volatility)."
    )
    return {"tnx": tnx, "vix": vix, "description": description}
```

### Step 4: Run all data fetcher tests

```bash
python -m pytest tests/test_data_fetcher.py -v
```

Expected: `5 passed`

### Step 5: Commit

```bash
git add backend/data_fetcher.py backend/tests/test_data_fetcher.py
git commit -m "feat: data fetcher - news headlines and macro context"
```

---

## Task 5: AI Analyzer

**Files:**
- Create: `backend/ai_analyzer.py`
- Create: `backend/tests/test_ai_analyzer.py`

### Step 1: Write failing tests `backend/tests/test_ai_analyzer.py`

```python
import pytest
import json
from backend.ai_analyzer import parse_ai_response, analyze_retail, analyze_institutional


def test_parse_valid_json():
    raw = '{"signal": "BUY", "confidence": 75, "reasoning": "Strong momentum", "key_risks": "Valuation"}'
    result = parse_ai_response(raw)
    assert result["signal"] == "BUY"
    assert result["confidence"] == 75
    assert result["reasoning"] == "Strong momentum"


def test_parse_json_embedded_in_text():
    raw = 'Here is my analysis: {"signal": "HOLD", "confidence": 50, "reasoning": "Mixed signals"}'
    result = parse_ai_response(raw)
    assert result["signal"] == "HOLD"


def test_parse_invalid_returns_hold_fallback():
    result = parse_ai_response("Sorry, I cannot provide financial advice.")
    assert result["signal"] == "HOLD"
    assert result["confidence"] == 0


def test_analyze_retail_calls_openai(mocker):
    mock_response = MagicMock()
    mock_response.choices[0].message.content = '{"signal": "BUY", "confidence": 80, "reasoning": "Positive news"}'
    mocker.patch("backend.ai_analyzer.client.chat.completions.create", return_value=mock_response)

    from unittest.mock import MagicMock
    result = analyze_retail("AAPL", "2026-02-28")
    assert result["signal"] in ("BUY", "SELL", "HOLD")
    assert 0 <= result["confidence"] <= 100


def test_analyze_institutional_includes_context(mocker):
    from unittest.mock import MagicMock
    mock_response = MagicMock()
    mock_response.choices[0].message.content = json.dumps({
        "signal": "SELL", "confidence": 65,
        "reasoning": "Overbought conditions", "key_risks": "Fed policy"
    })
    mock_create = mocker.patch(
        "backend.ai_analyzer.client.chat.completions.create",
        return_value=mock_response
    )

    context = {
        "trend_30d": 15.2, "rsi": 72.1, "vol_ratio": 1.3,
        "sector": "Technology", "sector_perf": 8.5,
        "headlines": ["Headline 1", "Headline 2", "Headline 3"],
        "macro": "10-year Treasury: 4.25%. VIX: 18.5 (moderate)."
    }
    result = analyze_institutional("AAPL", "2026-02-28", context)

    call_args = mock_create.call_args
    prompt_content = call_args[1]["messages"][0]["content"]
    assert "RSI" in prompt_content
    assert "AAPL" in prompt_content
    assert result["signal"] in ("BUY", "SELL", "HOLD")
```

### Step 2: Run tests to verify they fail

```bash
python -m pytest tests/test_ai_analyzer.py -v
```

Expected: `ImportError: cannot import name 'parse_ai_response'`

### Step 3: Write `backend/ai_analyzer.py`

```python
import json
import re
from openai import OpenAI
from backend.config import OPENAI_API_KEY

client = OpenAI(api_key=OPENAI_API_KEY)

VALID_SIGNALS = {"BUY", "SELL", "HOLD"}


def parse_ai_response(raw: str) -> dict:
    """
    Extract JSON from AI response. Returns fallback HOLD/0 on parse failure.
    Handles JSON embedded anywhere in a text response.
    """
    # Try direct parse first
    try:
        data = json.loads(raw.strip())
        return _validate_response(data)
    except json.JSONDecodeError:
        pass

    # Try extracting JSON block from text
    match = re.search(r"\{[^{}]+\}", raw, re.DOTALL)
    if match:
        try:
            data = json.loads(match.group())
            return _validate_response(data)
        except json.JSONDecodeError:
            pass

    return {"signal": "HOLD", "confidence": 0, "reasoning": "Parse failed", "key_risks": None}


def _validate_response(data: dict) -> dict:
    signal = str(data.get("signal", "HOLD")).upper()
    if signal not in VALID_SIGNALS:
        signal = "HOLD"
    confidence = max(0, min(100, int(data.get("confidence", 0))))
    reasoning = str(data.get("reasoning", ""))
    key_risks = data.get("key_risks", None)
    return {"signal": signal, "confidence": confidence, "reasoning": reasoning, "key_risks": key_risks}


def analyze_retail(ticker: str, run_date: str) -> dict:
    """
    Zero-context AI analysis (simulates retail investor asking ChatGPT).
    """
    prompt = (
        f"Today is {run_date}. Based on recent news, should I buy, sell, or hold {ticker}? "
        f"Return ONLY a JSON object with no extra text: "
        f'{{\"signal\": \"BUY|SELL|HOLD\", \"confidence\": 0-100, \"reasoning\": \"one sentence\"}}'
    )
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
        max_tokens=150,
    )
    raw = response.choices[0].message.content or ""
    result = parse_ai_response(raw)
    result["raw_response"] = raw
    return result


def analyze_institutional(ticker: str, run_date: str, context: dict) -> dict:
    """
    Rich-context AI analysis (simulates institutional AI with macro + technical data).
    """
    headlines = context.get("headlines", ["No news"] * 3)
    prompt = (
        f"Analyze {ticker} as of {run_date}.\n\n"
        f"Context:\n"
        f"- 30-day price trend: {context.get('trend_30d', 0)}%\n"
        f"- RSI (14d): {context.get('rsi', 50)}\n"
        f"- Volume vs 30d average: {context.get('vol_ratio', 1.0)}x\n"
        f"- Sector ({context.get('sector', 'Unknown')}) 30d performance: {context.get('sector_perf', 0)}%\n"
        f"- Recent headlines:\n"
        f"  1. {headlines[0] if len(headlines) > 0 else 'None'}\n"
        f"  2. {headlines[1] if len(headlines) > 1 else 'None'}\n"
        f"  3. {headlines[2] if len(headlines) > 2 else 'None'}\n"
        f"- Macro environment: {context.get('macro', '')}\n\n"
        f"Return ONLY a JSON object with no extra text: "
        f'{{\"signal\": \"BUY|SELL|HOLD\", \"confidence\": 0-100, '
        f'\"reasoning\": \"2-3 sentences\", \"key_risks\": \"1 sentence\"}}'
    )
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
        max_tokens=250,
    )
    raw = response.choices[0].message.content or ""
    result = parse_ai_response(raw)
    result["raw_response"] = raw
    return result
```

### Step 4: Run tests to verify they pass

```bash
python -m pytest tests/test_ai_analyzer.py -v
```

Expected: `5 passed`

### Step 5: Commit

```bash
git add backend/ai_analyzer.py backend/tests/test_ai_analyzer.py
git commit -m "feat: AI analyzer with retail and institutional prompts"
```

---

## Task 6: Portfolio Engine

**Files:**
- Create: `backend/portfolio.py`
- Create: `backend/tests/test_portfolio.py`

### Step 1: Write failing tests `backend/tests/test_portfolio.py`

```python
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
```

### Step 2: Run tests to verify they fail

```bash
python -m pytest tests/test_portfolio.py -v
```

Expected: `ImportError: cannot import name 'execute_trade'`

### Step 3: Write `backend/portfolio.py`

```python
from datetime import date
from sqlalchemy.orm import Session
from backend.models import Portfolio, Position, Trade, Snapshot
from backend.config import MAX_POSITION_FRACTION


def execute_trade(
    session: Session,
    portfolio: Portfolio,
    ticker: str,
    action: str,
    price: float,
    confidence: int,
) -> None:
    """
    Execute a virtual BUY or SELL. HOLD does nothing.
    Position size = cash * (confidence/100) * MAX_POSITION_FRACTION
    """
    if action == "HOLD" or price <= 0:
        return

    if action == "BUY":
        position_value = portfolio.cash_balance * (confidence / 100) * MAX_POSITION_FRACTION
        if position_value < 1.0:
            return
        shares = round(position_value / price, 4)
        cost = shares * price

        if cost > portfolio.cash_balance:
            shares = round(portfolio.cash_balance * 0.99 / price, 4)
            cost = shares * price

        portfolio.cash_balance -= cost

        pos = session.query(Position).filter_by(
            portfolio_id=portfolio.id, ticker=ticker
        ).first()
        if pos:
            total_cost = pos.shares * pos.avg_cost + cost
            pos.shares = round(pos.shares + shares, 4)
            pos.avg_cost = round(total_cost / pos.shares, 4) if pos.shares > 0 else price
        else:
            pos = Position(
                portfolio_id=portfolio.id,
                ticker=ticker,
                shares=shares,
                avg_cost=round(price, 4),
            )
            session.add(pos)

        session.add(Trade(
            portfolio_id=portfolio.id,
            ticker=ticker,
            action="BUY",
            price=price,
            shares=shares,
            value=cost,
        ))

    elif action == "SELL":
        pos = session.query(Position).filter_by(
            portfolio_id=portfolio.id, ticker=ticker
        ).first()
        if not pos or pos.shares <= 0:
            return

        proceeds = round(pos.shares * price, 4)
        portfolio.cash_balance += proceeds

        session.add(Trade(
            portfolio_id=portfolio.id,
            ticker=ticker,
            action="SELL",
            price=price,
            shares=pos.shares,
            value=proceeds,
        ))
        pos.shares = 0
        pos.avg_cost = 0


def take_snapshot(
    session: Session,
    portfolio: Portfolio,
    snapshot_date: date,
    current_prices: dict[str, float],
) -> None:
    """
    Record total portfolio value = cash + sum(position_shares * current_price).
    """
    positions = session.query(Position).filter_by(portfolio_id=portfolio.id).all()
    holdings_value = sum(
        pos.shares * current_prices.get(pos.ticker, pos.avg_cost)
        for pos in positions
        if pos.shares > 0
    )
    total_value = round(portfolio.cash_balance + holdings_value, 2)

    existing = session.query(Snapshot).filter_by(
        portfolio_id=portfolio.id, date=snapshot_date
    ).first()
    if existing:
        existing.total_value = total_value
    else:
        session.add(Snapshot(
            portfolio_id=portfolio.id,
            date=snapshot_date,
            total_value=total_value,
        ))


def get_portfolio_summary(session: Session, portfolio_name: str) -> dict:
    """Return portfolio stats for the API."""
    portfolio = session.query(Portfolio).filter_by(name=portfolio_name).first()
    if not portfolio:
        return {}

    positions = session.query(Position).filter_by(portfolio_id=portfolio.id).all()
    snapshots = session.query(Snapshot).filter_by(
        portfolio_id=portfolio.id
    ).order_by(Snapshot.date).all()

    start_value = 100_000.0
    current_value = snapshots[-1].total_value if snapshots else start_value
    pnl_pct = round((current_value - start_value) / start_value * 100, 2)

    return {
        "name": portfolio.name,
        "cash_balance": round(portfolio.cash_balance, 2),
        "current_value": current_value,
        "pnl_pct": pnl_pct,
        "positions": [
            {"ticker": p.ticker, "shares": p.shares, "avg_cost": p.avg_cost}
            for p in positions if p.shares > 0
        ],
        "snapshots": [
            {"date": str(s.date), "total_value": s.total_value}
            for s in snapshots
        ],
    }
```

### Step 4: Run tests to verify they pass

```bash
python -m pytest tests/test_portfolio.py -v
```

Expected: `4 passed`

### Step 5: Commit

```bash
git add backend/portfolio.py backend/tests/test_portfolio.py
git commit -m "feat: portfolio engine with conviction-weighted trade execution"
```

---

## Task 7: Benchmark Strategies

**Files:**
- Create: `backend/benchmarks.py`
- Create: `backend/tests/test_benchmarks.py`

### Step 1: Write failing tests `backend/tests/test_benchmarks.py`

```python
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
```

### Step 2: Run tests to verify they fail

```bash
python -m pytest tests/test_benchmarks.py -v
```

Expected: `ImportError`

### Step 3: Write `backend/benchmarks.py`

```python
import random
from datetime import date
from sqlalchemy.orm import Session
from backend.models import Portfolio, Position, Trade, Snapshot
from backend.portfolio import execute_trade, take_snapshot


def update_spy(session: Session, run_date: date, spy_price: float) -> None:
    """Buy-and-hold SPY. Only buys once on the first run."""
    portfolio = session.query(Portfolio).filter_by(name="spy").first()
    if not portfolio:
        return

    existing = session.query(Trade).filter_by(
        portfolio_id=portfolio.id, ticker="SPY"
    ).first()
    if not existing:
        # Buy as much SPY as possible on day 1
        shares = round(portfolio.cash_balance * 0.99 / spy_price, 4)
        cost = shares * spy_price
        portfolio.cash_balance -= cost
        pos = Position(
            portfolio_id=portfolio.id,
            ticker="SPY",
            shares=shares,
            avg_cost=spy_price,
        )
        session.add(pos)
        session.add(Trade(
            portfolio_id=portfolio.id,
            ticker="SPY",
            action="BUY",
            price=spy_price,
            shares=shares,
            value=cost,
        ))

    take_snapshot(session, portfolio, run_date, {"SPY": spy_price})


def update_random(session: Session, run_date: date, prices: dict[str, float]) -> None:
    """Random BUY/SELL/HOLD each day with confidence=50."""
    portfolio = session.query(Portfolio).filter_by(name="random").first()
    if not portfolio:
        return

    for ticker, price in prices.items():
        action = random.choice(["BUY", "SELL", "HOLD"])
        execute_trade(session, portfolio, ticker, action, price=price, confidence=50)

    take_snapshot(session, portfolio, run_date, prices)


def update_momentum(
    session: Session,
    run_date: date,
    prices: dict[str, float],
    is_weekly_rebalance: bool = False,
) -> None:
    """
    Momentum strategy: hold the top 20 S&P 500 stocks by volume.
    Rebalances weekly: sells all and re-buys equally.
    On non-rebalance days, just takes a snapshot.
    """
    portfolio = session.query(Portfolio).filter_by(name="momentum").first()
    if not portfolio:
        return

    if is_weekly_rebalance and prices:
        # Sell all current positions
        positions = session.query(Position).filter_by(
            portfolio_id=portfolio.id
        ).all()
        for pos in positions:
            if pos.shares > 0 and pos.ticker in prices:
                execute_trade(
                    session, portfolio, pos.ticker, "SELL",
                    price=prices[pos.ticker], confidence=100
                )

        # Buy equally across all tickers
        n = len(prices)
        if n > 0:
            per_stock_budget = portfolio.cash_balance / n * 0.98
            for ticker, price in prices.items():
                if price > 0:
                    shares = round(per_stock_budget / price, 4)
                    cost = shares * price
                    portfolio.cash_balance -= cost
                    pos = session.query(Position).filter_by(
                        portfolio_id=portfolio.id, ticker=ticker
                    ).first()
                    if pos:
                        pos.shares = shares
                        pos.avg_cost = price
                    else:
                        session.add(Position(
                            portfolio_id=portfolio.id,
                            ticker=ticker,
                            shares=shares,
                            avg_cost=price,
                        ))
                    session.add(Trade(
                        portfolio_id=portfolio.id,
                        ticker=ticker,
                        action="BUY",
                        price=price,
                        shares=shares,
                        value=cost,
                    ))

    take_snapshot(session, portfolio, run_date, prices)
```

### Step 4: Run tests to verify they pass

```bash
python -m pytest tests/test_benchmarks.py -v
```

Expected: `3 passed`

### Step 5: Commit

```bash
git add backend/benchmarks.py backend/tests/test_benchmarks.py
git commit -m "feat: SPY buy-and-hold, random, and momentum benchmark strategies"
```

---

## Task 8: Daily Run Orchestrator

**Files:**
- Create: `backend/runner.py`
- Create: `backend/tests/test_runner.py`

### Step 1: Write failing test `backend/tests/test_runner.py`

```python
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
```

### Step 2: Run test to verify it fails

```bash
python -m pytest tests/test_runner.py -v
```

Expected: `ImportError: cannot import name 'run_daily_pipeline'`

### Step 3: Write `backend/runner.py`

```python
import logging
from datetime import date
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from backend.models import DailyRun, Analysis, ModeEnum
from backend.data_fetcher import (
    get_top_20_by_volume,
    get_stock_data,
    get_news_headlines,
    get_macro_context,
)
from backend.ai_analyzer import analyze_retail, analyze_institutional
from backend.portfolio import execute_trade, take_snapshot, get_portfolio_summary
from backend.benchmarks import update_spy, update_random, update_momentum
from backend.database import SessionLocal

logger = logging.getLogger(__name__)


def get_spy_price() -> float:
    """Fetch current SPY price."""
    import yfinance as yf
    hist = yf.Ticker("SPY").history(period="2d")
    return float(hist["Close"].iloc[-1]) if not hist.empty else 500.0


def get_sector_performance(sector_etf: str) -> float:
    """Get 30d performance % for a sector ETF."""
    import yfinance as yf
    hist = yf.Ticker(sector_etf).history(period="35d")
    if len(hist) < 2:
        return 0.0
    start = float(hist["Close"].iloc[0])
    end = float(hist["Close"].iloc[-1])
    return round((end - start) / start * 100, 2)


SECTOR_ETF_MAP = {
    "Technology": "XLK",
    "Financials": "XLF",
    "Health Care": "XLV",
    "Consumer Discretionary": "XLY",
    "Energy": "XLE",
    "Industrials": "XLI",
    "Materials": "XLB",
    "Utilities": "XLU",
    "Real Estate": "XLRE",
    "Communication Services": "XLC",
    "Consumer Staples": "XLP",
}


def run_daily_pipeline(engine=None) -> None:
    """
    Full daily pipeline: fetch data → AI analysis → trade execution → snapshots.
    """
    if engine is None:
        from backend.database import engine as default_engine
        engine = default_engine

    run_date = date.today()
    logger.info(f"Starting daily pipeline for {run_date}")

    with Session(engine) as session:
        daily_run = DailyRun(run_date=run_date, status="running")
        session.add(daily_run)
        session.commit()
        run_id = daily_run.id

    try:
        tickers = get_top_20_by_volume()
        macro = get_macro_context()
        spy_price = get_spy_price()
        current_prices: dict[str, float] = {}

        with Session(engine) as session:
            for ticker in tickers:
                logger.info(f"Analyzing {ticker}...")
                stock_data = get_stock_data(ticker)
                headlines = get_news_headlines(ticker)
                current_prices[ticker] = stock_data["price"]

                sector_etf = SECTOR_ETF_MAP.get(stock_data["sector"], "SPY")
                sector_perf = get_sector_performance(sector_etf)

                # Retail analysis
                retail = analyze_retail(ticker, str(run_date))
                session.add(Analysis(
                    run_id=run_id,
                    ticker=ticker,
                    mode=ModeEnum.RETAIL,
                    signal=retail["signal"],
                    confidence=retail["confidence"],
                    reasoning=retail["reasoning"],
                    key_risks=retail.get("key_risks"),
                    raw_response=retail.get("raw_response", ""),
                ))

                # Institutional analysis
                context = {
                    "trend_30d": stock_data["trend_30d"],
                    "rsi": stock_data["rsi"],
                    "vol_ratio": stock_data["vol_ratio"],
                    "sector": stock_data["sector"],
                    "sector_perf": sector_perf,
                    "headlines": headlines,
                    "macro": macro["description"],
                }
                inst = analyze_institutional(ticker, str(run_date), context)
                session.add(Analysis(
                    run_id=run_id,
                    ticker=ticker,
                    mode=ModeEnum.INSTITUTIONAL,
                    signal=inst["signal"],
                    confidence=inst["confidence"],
                    reasoning=inst["reasoning"],
                    key_risks=inst.get("key_risks"),
                    raw_response=inst.get("raw_response", ""),
                ))

                # Execute trades
                retail_portfolio = session.query(
                    __import__("backend.models", fromlist=["Portfolio"]).Portfolio
                ).filter_by(name="retail_ai").first()
                inst_portfolio = session.query(
                    __import__("backend.models", fromlist=["Portfolio"]).Portfolio
                ).filter_by(name="institutional_ai").first()

                if retail_portfolio:
                    execute_trade(session, retail_portfolio, ticker, retail["signal"],
                                  price=stock_data["price"], confidence=retail["confidence"])
                if inst_portfolio:
                    execute_trade(session, inst_portfolio, ticker, inst["signal"],
                                  price=stock_data["price"], confidence=inst["confidence"])

            session.commit()

            # Snapshots for AI portfolios
            for name in ["retail_ai", "institutional_ai"]:
                from backend.models import Portfolio
                p = session.query(Portfolio).filter_by(name=name).first()
                if p:
                    take_snapshot(session, p, run_date, current_prices)

            # Benchmarks
            update_spy(session, run_date, spy_price)
            run_date_weekday = run_date.isoweekday()
            is_weekly = run_date_weekday == 1  # Monday
            update_random(session, run_date, current_prices)
            update_momentum(session, run_date, current_prices, is_weekly_rebalance=is_weekly)
            session.commit()

        # Mark run complete
        with Session(engine) as session:
            run = session.query(DailyRun).filter_by(id=run_id).first()
            run.status = "complete"
            run.tickers_analyzed = ",".join(tickers)
            session.commit()

        logger.info(f"Daily pipeline complete for {run_date}")

    except Exception as e:
        logger.error(f"Pipeline failed: {e}", exc_info=True)
        with Session(engine) as session:
            run = session.query(DailyRun).filter_by(id=run_id).first()
            if run:
                run.status = "failed"
                run.error_msg = str(e)
                session.commit()
        raise
```

### Step 4: Fix the import style in runner.py (clean up the `__import__` usage)

Edit `backend/runner.py`, replace the two `__import__` lines with a proper import at the top. Add `from backend.models import Portfolio` to the imports at the top of the file and remove the inline `__import__` calls:

```python
# Replace the two execute_trade blocks with:
from backend.models import DailyRun, Analysis, ModeEnum, Portfolio

# Then the execute_trade calls become:
retail_portfolio = session.query(Portfolio).filter_by(name="retail_ai").first()
inst_portfolio = session.query(Portfolio).filter_by(name="institutional_ai").first()
```

### Step 5: Run tests to verify they pass

```bash
python -m pytest tests/test_runner.py -v
```

Expected: `1 passed`

### Step 6: Run all tests

```bash
python -m pytest tests/ -v
```

Expected: all tests pass

### Step 7: Commit

```bash
git add backend/runner.py backend/tests/test_runner.py
git commit -m "feat: daily run orchestrator pipeline"
```

---

## Task 9: FastAPI App + Endpoints

**Files:**
- Create: `backend/main.py`
- Create: `backend/tests/test_api.py`

### Step 1: Write failing tests `backend/tests/test_api.py`

```python
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from datetime import date
from backend.models import Base, Portfolio, Analysis, DailyRun, Snapshot, ModeEnum


@pytest.fixture
def client_with_db(mocker):
    engine = create_engine("sqlite:///:memory:")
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
```

### Step 2: Run tests to verify they fail

```bash
python -m pytest tests/test_api.py -v
```

Expected: `ImportError: cannot import name 'app'`

### Step 3: Write `backend/main.py`

```python
from fastapi import FastAPI, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import desc
from datetime import date, timedelta
from typing import Optional

from backend.database import engine, SessionLocal, init_db
from backend.models import (
    Analysis, DailyRun, Portfolio, Position, Snapshot, ModeEnum
)
from backend.portfolio import get_portfolio_summary
from backend.runner import run_daily_pipeline

app = FastAPI(title="AI Market Observatory")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.on_event("startup")
def startup():
    init_db()


# ── Signals ──────────────────────────────────────────────────────────────────

@app.get("/api/signals/latest")
def signals_latest(db: Session = Depends(get_db)):
    latest_run = db.query(DailyRun).filter_by(status="complete").order_by(
        desc(DailyRun.run_date)
    ).first()

    if not latest_run:
        return {"signals": [], "run_date": None}

    analyses = db.query(Analysis).filter_by(run_id=latest_run.id).all()

    tickers = list({a.ticker for a in analyses})
    signals = []
    for ticker in sorted(tickers):
        retail = next((a for a in analyses if a.ticker == ticker and a.mode == ModeEnum.RETAIL), None)
        inst = next((a for a in analyses if a.ticker == ticker and a.mode == ModeEnum.INSTITUTIONAL), None)
        divergent = (
            retail is not None and inst is not None
            and retail.signal != inst.signal
        )
        signals.append({
            "ticker": ticker,
            "retail": {
                "signal": retail.signal if retail else None,
                "confidence": retail.confidence if retail else None,
                "reasoning": retail.reasoning if retail else None,
            },
            "institutional": {
                "signal": inst.signal if inst else None,
                "confidence": inst.confidence if inst else None,
                "reasoning": inst.reasoning if inst else None,
                "key_risks": inst.key_risks if inst else None,
            },
            "divergent": divergent,
        })

    return {"signals": signals, "run_date": str(latest_run.run_date)}


@app.get("/api/signals/history")
def signals_history(ticker: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(Analysis)
    if ticker:
        query = query.filter_by(ticker=ticker.upper())
    analyses = query.order_by(desc(Analysis.created_at)).limit(500).all()
    return {"analyses": [
        {
            "id": a.id,
            "ticker": a.ticker,
            "mode": a.mode,
            "signal": a.signal,
            "confidence": a.confidence,
            "reasoning": a.reasoning,
            "key_risks": a.key_risks,
            "created_at": str(a.created_at),
        }
        for a in analyses
    ]}


# ── Portfolio ─────────────────────────────────────────────────────────────────

@app.get("/api/portfolio/{name}")
def portfolio_detail(name: str, db: Session = Depends(get_db)):
    return get_portfolio_summary(db, name)


@app.get("/api/portfolio/comparison")
def portfolio_comparison(db: Session = Depends(get_db)):
    names = ["retail_ai", "institutional_ai", "spy", "random", "momentum"]
    portfolios = []
    for name in names:
        summary = get_portfolio_summary(db, name)
        if summary:
            portfolios.append(summary)
    return {"portfolios": portfolios}


# ── Divergence ────────────────────────────────────────────────────────────────

@app.get("/api/divergence")
def divergence(db: Session = Depends(get_db)):
    runs = db.query(DailyRun).filter_by(status="complete").order_by(
        desc(DailyRun.run_date)
    ).limit(60).all()

    divergences = []
    for run in runs:
        analyses = db.query(Analysis).filter_by(run_id=run.id).all()
        tickers = list({a.ticker for a in analyses})
        for ticker in tickers:
            retail = next((a for a in analyses if a.ticker == ticker and a.mode == ModeEnum.RETAIL), None)
            inst = next((a for a in analyses if a.ticker == ticker and a.mode == ModeEnum.INSTITUTIONAL), None)
            if retail and inst and retail.signal != inst.signal:
                divergences.append({
                    "date": str(run.run_date),
                    "ticker": ticker,
                    "retail_signal": retail.signal,
                    "retail_confidence": retail.confidence,
                    "institutional_signal": inst.signal,
                    "institutional_confidence": inst.confidence,
                    "institutional_reasoning": inst.reasoning,
                })

    return {"divergences": divergences}


# ── Manual Trigger ────────────────────────────────────────────────────────────

@app.post("/api/run/trigger")
def trigger_run(background_tasks: BackgroundTasks):
    background_tasks.add_task(run_daily_pipeline)
    return {"status": "started", "message": "Daily pipeline triggered in background"}


# ── Scheduler ─────────────────────────────────────────────────────────────────

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from backend.config import DAILY_RUN_HOUR, DAILY_RUN_MINUTE
import pytz

scheduler = BackgroundScheduler(timezone=pytz.timezone("America/New_York"))
scheduler.add_job(
    run_daily_pipeline,
    CronTrigger(
        day_of_week="mon-fri",
        hour=DAILY_RUN_HOUR,
        minute=DAILY_RUN_MINUTE,
        timezone=pytz.timezone("America/New_York"),
    ),
    id="daily_pipeline",
    replace_existing=True,
)
scheduler.start()
```

### Step 4: Add `pytz` to requirements.txt

```
pytz==2024.2
```

Install it:
```bash
pip install pytz==2024.2
```

### Step 5: Run tests to verify they pass

```bash
python -m pytest tests/test_api.py -v
```

Expected: `3 passed`

### Step 6: Run full test suite

```bash
python -m pytest tests/ -v
```

Expected: all tests pass

### Step 7: Smoke-test the server locally

```bash
uvicorn backend.main:app --reload --port 8000
```

In a second terminal:
```bash
curl http://localhost:8000/api/signals/latest
curl http://localhost:8000/api/portfolio/comparison
curl http://localhost:8000/api/divergence
```

Expected: all return JSON with empty-but-valid shapes.

### Step 8: Commit

```bash
git add backend/main.py backend/requirements.txt backend/tests/test_api.py
git commit -m "feat: FastAPI app with all endpoints and APScheduler"
```

---

## Task 10: Frontend Setup

**Files:**
- Create: `frontend/` (Vite + React + TypeScript + Tailwind project)
- Create: `frontend/src/api/client.ts`

### Step 1: Scaffold the Vite project

```bash
cd /Users/jjmacbookpro/Documents/ai-market-observatory
npm create vite@latest frontend -- --template react-ts
cd frontend
npm install
npm install recharts axios react-router-dom
npm install -D tailwindcss postcss autoprefixer @types/node
npx tailwindcss init -p
```

### Step 2: Configure Tailwind — update `frontend/tailwind.config.js`

```js
/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        buy: "#22c55e",
        sell: "#ef4444",
        hold: "#f59e0b",
        diverge: "#8b5cf6",
      },
    },
  },
  plugins: [],
}
```

### Step 3: Update `frontend/src/index.css` — replace contents

```css
@tailwind base;
@tailwind components;
@tailwind utilities;

body {
  @apply bg-gray-950 text-gray-100 font-mono;
}
```

### Step 4: Configure Vite proxy — update `frontend/vite.config.ts`

```typescript
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': 'http://localhost:8000',
    },
  },
})
```

### Step 5: Write `frontend/src/api/client.ts`

```typescript
import axios from 'axios'

const api = axios.create({ baseURL: '/api' })

export interface SignalEntry {
  ticker: string
  retail: { signal: string; confidence: number; reasoning: string }
  institutional: { signal: string; confidence: number; reasoning: string; key_risks: string | null }
  divergent: boolean
}

export interface PortfolioSummary {
  name: string
  cash_balance: number
  current_value: number
  pnl_pct: number
  snapshots: { date: string; total_value: number }[]
}

export interface DivergenceEntry {
  date: string
  ticker: string
  retail_signal: string
  retail_confidence: number
  institutional_signal: string
  institutional_confidence: number
  institutional_reasoning: string
}

export const getLatestSignals = () =>
  api.get<{ signals: SignalEntry[]; run_date: string | null }>('/signals/latest')

export const getPortfolioComparison = () =>
  api.get<{ portfolios: PortfolioSummary[] }>('/portfolio/comparison')

export const getDivergences = () =>
  api.get<{ divergences: DivergenceEntry[] }>('/divergence')

export const getSignalHistory = (ticker?: string) =>
  api.get('/signals/history', { params: ticker ? { ticker } : {} })

export const triggerRun = () => api.post('/run/trigger')
```

### Step 6: Verify dev server starts

```bash
cd frontend
npm run dev
```

Expected: Vite dev server on http://localhost:5173 with default React page.

### Step 7: Commit

```bash
cd /Users/jjmacbookpro/Documents/ai-market-observatory
git add frontend/
git commit -m "feat: React + Vite + Tailwind frontend scaffolding and API client"
```

---

## Task 11: Today's Signals Page

**Files:**
- Create: `frontend/src/pages/SignalsPage.tsx`
- Create: `frontend/src/components/SignalBadge.tsx`
- Create: `frontend/src/components/ConfidenceBar.tsx`
- Modify: `frontend/src/App.tsx`

### Step 1: Write `frontend/src/components/SignalBadge.tsx`

```tsx
interface Props {
  signal: string
}

const COLORS: Record<string, string> = {
  BUY: 'bg-buy text-white',
  SELL: 'bg-sell text-white',
  HOLD: 'bg-hold text-gray-900',
}

export function SignalBadge({ signal }: Props) {
  return (
    <span className={`px-2 py-0.5 rounded text-xs font-bold ${COLORS[signal] ?? 'bg-gray-700'}`}>
      {signal}
    </span>
  )
}
```

### Step 2: Write `frontend/src/components/ConfidenceBar.tsx`

```tsx
interface Props {
  value: number  // 0-100
}

export function ConfidenceBar({ value }: Props) {
  const color = value >= 70 ? 'bg-green-500' : value >= 40 ? 'bg-yellow-500' : 'bg-red-500'
  return (
    <div className="flex items-center gap-2 w-full">
      <div className="flex-1 bg-gray-700 rounded h-2">
        <div className={`h-2 rounded ${color}`} style={{ width: `${value}%` }} />
      </div>
      <span className="text-xs text-gray-400 w-8 text-right">{value}%</span>
    </div>
  )
}
```

### Step 3: Write `frontend/src/pages/SignalsPage.tsx`

```tsx
import { useEffect, useState } from 'react'
import { getLatestSignals, triggerRun, SignalEntry } from '../api/client'
import { SignalBadge } from '../components/SignalBadge'
import { ConfidenceBar } from '../components/ConfidenceBar'

export function SignalsPage() {
  const [signals, setSignals] = useState<SignalEntry[]>([])
  const [runDate, setRunDate] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [triggering, setTriggering] = useState(false)

  useEffect(() => {
    getLatestSignals().then(r => {
      setSignals(r.data.signals)
      setRunDate(r.data.run_date)
      setLoading(false)
    })
  }, [])

  const handleTrigger = async () => {
    setTriggering(true)
    await triggerRun()
    setTimeout(() => setTriggering(false), 3000)
  }

  if (loading) return <div className="p-8 text-gray-400">Loading signals...</div>

  return (
    <div className="p-6">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-white">Today's Signals</h1>
          {runDate && <p className="text-sm text-gray-400 mt-1">Last run: {runDate}</p>}
        </div>
        <button
          onClick={handleTrigger}
          disabled={triggering}
          className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 rounded text-sm font-medium transition"
        >
          {triggering ? 'Triggering...' : 'Run Analysis Now'}
        </button>
      </div>

      {signals.length === 0 ? (
        <div className="text-gray-500 text-center py-20">
          No analysis data yet. Click "Run Analysis Now" to start.
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-gray-400 border-b border-gray-800">
                <th className="text-left py-3 pr-4">Ticker</th>
                <th className="text-left py-3 pr-4">Retail AI</th>
                <th className="text-left py-3 pr-8 w-32">Confidence</th>
                <th className="text-left py-3 pr-4">Institutional AI</th>
                <th className="text-left py-3 pr-8 w-32">Confidence</th>
                <th className="text-left py-3">Status</th>
              </tr>
            </thead>
            <tbody>
              {signals.map(s => (
                <tr key={s.ticker} className="border-b border-gray-800/50 hover:bg-gray-900 group">
                  <td className="py-3 pr-4 font-bold text-white">{s.ticker}</td>
                  <td className="py-3 pr-4">
                    <div className="flex flex-col gap-1">
                      <SignalBadge signal={s.retail.signal} />
                      <span className="text-xs text-gray-500 max-w-xs truncate">{s.retail.reasoning}</span>
                    </div>
                  </td>
                  <td className="py-3 pr-8">
                    <ConfidenceBar value={s.retail.confidence} />
                  </td>
                  <td className="py-3 pr-4">
                    <div className="flex flex-col gap-1">
                      <SignalBadge signal={s.institutional.signal} />
                      <span className="text-xs text-gray-500 max-w-xs truncate">{s.institutional.reasoning}</span>
                    </div>
                  </td>
                  <td className="py-3 pr-8">
                    <ConfidenceBar value={s.institutional.confidence} />
                  </td>
                  <td className="py-3">
                    {s.divergent ? (
                      <span className="px-2 py-0.5 rounded bg-diverge/20 text-diverge text-xs font-bold border border-diverge/30">
                        DIVERGENCE
                      </span>
                    ) : (
                      <span className="text-xs text-gray-600">—</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
```

### Step 4: Write `frontend/src/App.tsx`

```tsx
import { BrowserRouter, Routes, Route, NavLink } from 'react-router-dom'
import { SignalsPage } from './pages/SignalsPage'

function Nav() {
  const linkClass = ({ isActive }: { isActive: boolean }) =>
    `px-3 py-2 rounded text-sm font-medium transition ${
      isActive ? 'bg-gray-800 text-white' : 'text-gray-400 hover:text-white'
    }`
  return (
    <nav className="border-b border-gray-800 px-6 py-3 flex items-center gap-1">
      <span className="text-white font-bold mr-6">AI Market Observatory</span>
      <NavLink to="/" end className={linkClass}>Signals</NavLink>
      <NavLink to="/race" className={linkClass}>Portfolio Race</NavLink>
      <NavLink to="/divergence" className={linkClass}>Divergence Log</NavLink>
    </nav>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <div className="min-h-screen">
        <Nav />
        <Routes>
          <Route path="/" element={<SignalsPage />} />
          <Route path="/race" element={<div className="p-8 text-gray-400">Portfolio Race — coming next</div>} />
          <Route path="/divergence" element={<div className="p-8 text-gray-400">Divergence Log — coming next</div>} />
        </Routes>
      </div>
    </BrowserRouter>
  )
}
```

### Step 5: Verify the page renders

```bash
cd frontend && npm run dev
```

Open http://localhost:5173 — should show the Signals page with nav bar and empty state message.

### Step 6: Commit

```bash
cd /Users/jjmacbookpro/Documents/ai-market-observatory
git add frontend/src/
git commit -m "feat: Today's Signals page with retail vs institutional comparison"
```

---

## Task 12: Portfolio Race Page

**Files:**
- Create: `frontend/src/pages/PortfolioRacePage.tsx`
- Modify: `frontend/src/App.tsx`

### Step 1: Write `frontend/src/pages/PortfolioRacePage.tsx`

```tsx
import { useEffect, useState } from 'react'
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, Legend, ResponsiveContainer
} from 'recharts'
import { getPortfolioComparison, PortfolioSummary } from '../api/client'

const PORTFOLIO_COLORS: Record<string, string> = {
  retail_ai: '#60a5fa',
  institutional_ai: '#34d399',
  spy: '#f59e0b',
  random: '#9ca3af',
  momentum: '#f472b6',
}

const LABELS: Record<string, string> = {
  retail_ai: 'Retail AI',
  institutional_ai: 'Institutional AI',
  spy: 'S&P 500 (SPY)',
  random: 'Random',
  momentum: 'Momentum',
}

function buildChartData(portfolios: PortfolioSummary[]) {
  const dateMap: Record<string, Record<string, number>> = {}
  for (const p of portfolios) {
    for (const snap of p.snapshots) {
      if (!dateMap[snap.date]) dateMap[snap.date] = {}
      const pct = ((snap.total_value - 100_000) / 100_000) * 100
      dateMap[snap.date][p.name] = Math.round(pct * 100) / 100
    }
  }
  return Object.entries(dateMap)
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([date, values]) => ({ date, ...values }))
}

export function PortfolioRacePage() {
  const [portfolios, setPortfolios] = useState<PortfolioSummary[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    getPortfolioComparison().then(r => {
      setPortfolios(r.data.portfolios)
      setLoading(false)
    })
  }, [])

  if (loading) return <div className="p-8 text-gray-400">Loading portfolio data...</div>

  const chartData = buildChartData(portfolios)

  return (
    <div className="p-6">
      <h1 className="text-2xl font-bold text-white mb-2">Portfolio Race</h1>
      <p className="text-sm text-gray-400 mb-6">Cumulative return % from inception ($100k each)</p>

      {/* Summary cards */}
      <div className="grid grid-cols-5 gap-3 mb-8">
        {portfolios.map(p => (
          <div key={p.name} className="bg-gray-900 border border-gray-800 rounded-lg p-4">
            <div className="text-xs text-gray-400 mb-1">{LABELS[p.name] ?? p.name}</div>
            <div className={`text-xl font-bold ${p.pnl_pct >= 0 ? 'text-green-400' : 'text-red-400'}`}>
              {p.pnl_pct >= 0 ? '+' : ''}{p.pnl_pct}%
            </div>
            <div className="text-xs text-gray-500 mt-1">${p.current_value.toLocaleString()}</div>
          </div>
        ))}
      </div>

      {/* Line chart */}
      {chartData.length === 0 ? (
        <div className="text-gray-500 text-center py-20">
          No portfolio history yet. Run the daily pipeline to accumulate data.
        </div>
      ) : (
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <ResponsiveContainer width="100%" height={400}>
            <LineChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey="date" tick={{ fill: '#9ca3af', fontSize: 11 }} />
              <YAxis
                tickFormatter={(v) => `${v}%`}
                tick={{ fill: '#9ca3af', fontSize: 11 }}
              />
              <Tooltip
                formatter={(value: number) => [`${value}%`]}
                contentStyle={{ backgroundColor: '#111827', border: '1px solid #374151' }}
                labelStyle={{ color: '#e5e7eb' }}
              />
              <Legend />
              {portfolios.map(p => (
                <Line
                  key={p.name}
                  type="monotone"
                  dataKey={p.name}
                  name={LABELS[p.name] ?? p.name}
                  stroke={PORTFOLIO_COLORS[p.name] ?? '#6b7280'}
                  dot={false}
                  strokeWidth={2}
                />
              ))}
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}
    </div>
  )
}
```

### Step 2: Update `frontend/src/App.tsx` — add import and route

```tsx
import { PortfolioRacePage } from './pages/PortfolioRacePage'

// In Routes:
<Route path="/race" element={<PortfolioRacePage />} />
```

### Step 3: Verify the page renders

Open http://localhost:5173/race — should show 5 summary cards and empty chart state.

### Step 4: Commit

```bash
git add frontend/src/pages/PortfolioRacePage.tsx frontend/src/App.tsx
git commit -m "feat: Portfolio Race page with cumulative return line chart"
```

---

## Task 13: Divergence Log Page

**Files:**
- Create: `frontend/src/pages/DivergencePage.tsx`
- Modify: `frontend/src/App.tsx`

### Step 1: Write `frontend/src/pages/DivergencePage.tsx`

```tsx
import { useEffect, useState } from 'react'
import { getDivergences, DivergenceEntry } from '../api/client'
import { SignalBadge } from '../components/SignalBadge'

export function DivergencePage() {
  const [divergences, setDivergences] = useState<DivergenceEntry[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    getDivergences().then(r => {
      setDivergences(r.data.divergences)
      setLoading(false)
    })
  }, [])

  if (loading) return <div className="p-8 text-gray-400">Loading divergence data...</div>

  const instWins = divergences.filter(d => {
    // We'd need outcome data here; placeholder for now
    return false
  }).length

  return (
    <div className="p-6">
      <h1 className="text-2xl font-bold text-white mb-2">Divergence Log</h1>
      <p className="text-sm text-gray-400 mb-2">
        Events where Retail AI and Institutional AI disagreed.
        <span className="text-purple-400 ml-2">
          {divergences.length} divergence{divergences.length !== 1 ? 's' : ''} recorded.
        </span>
      </p>

      <div className="bg-gray-900/50 border border-gray-800 rounded-lg p-3 mb-6 text-sm text-gray-400">
        <strong className="text-gray-200">Hypothesis:</strong> When divergence is high, does institutional AI outperform?
        This log accumulates evidence over time.
      </div>

      {divergences.length === 0 ? (
        <div className="text-gray-500 text-center py-20">
          No divergences recorded yet. Divergences appear after multiple daily runs.
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-gray-400 border-b border-gray-800">
                <th className="text-left py-3 pr-4">Date</th>
                <th className="text-left py-3 pr-4">Ticker</th>
                <th className="text-left py-3 pr-4">Retail Says</th>
                <th className="text-left py-3 pr-4">Institutional Says</th>
                <th className="text-left py-3">Institutional Reasoning</th>
              </tr>
            </thead>
            <tbody>
              {divergences.map((d, i) => (
                <tr key={i} className="border-b border-gray-800/50 hover:bg-gray-900">
                  <td className="py-3 pr-4 text-gray-400 whitespace-nowrap">{d.date}</td>
                  <td className="py-3 pr-4 font-bold text-white">{d.ticker}</td>
                  <td className="py-3 pr-4">
                    <SignalBadge signal={d.retail_signal} />
                    <span className="text-xs text-gray-500 ml-1">{d.retail_confidence}%</span>
                  </td>
                  <td className="py-3 pr-4">
                    <SignalBadge signal={d.institutional_signal} />
                    <span className="text-xs text-gray-500 ml-1">{d.institutional_confidence}%</span>
                  </td>
                  <td className="py-3 text-gray-400 text-xs max-w-sm">{d.institutional_reasoning}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
```

### Step 2: Update `frontend/src/App.tsx` — add import and route

```tsx
import { DivergencePage } from './pages/DivergencePage'

// In Routes:
<Route path="/divergence" element={<DivergencePage />} />
```

### Step 3: Verify the page renders

Open http://localhost:5173/divergence — nav and empty state visible.

### Step 4: Commit

```bash
git add frontend/src/pages/DivergencePage.tsx frontend/src/App.tsx
git commit -m "feat: Divergence Log page"
```

---

## Task 14: End-to-End Smoke Test

**Files:**
- Create: `backend/tests/test_smoke.py`

### Step 1: Write `backend/tests/test_smoke.py`

```python
"""
Smoke test: runs the full pipeline against a mock OpenAI + mock yfinance
and verifies data flows from analysis → trades → snapshots → API.
"""
import pytest
import json
from datetime import date
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from fastapi.testclient import TestClient

from backend.models import Base, Portfolio, DailyRun, Analysis, Snapshot


@pytest.fixture
def full_stack(mocker):
    engine = create_engine("sqlite:///:memory:")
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

    from backend.database import init_db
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
```

### Step 2: Run smoke tests

```bash
python -m pytest tests/test_smoke.py -v
```

Expected: `3 passed`

### Step 3: Run full test suite one final time

```bash
python -m pytest tests/ -v --tb=short
```

Expected: all tests pass

### Step 4: Final commit

```bash
git add backend/tests/test_smoke.py
git commit -m "test: end-to-end smoke tests for full pipeline and API"
```

---

## Running the App

### Backend
```bash
cd backend
source venv/bin/activate
cp .env.example .env
# Edit .env with your OPENAI_API_KEY
uvicorn backend.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm run dev
```

Open http://localhost:5173. To trigger your first analysis run, visit the Signals page and click "Run Analysis Now". This calls the backend which fires the full pipeline in the background (takes ~2-5 minutes depending on OpenAI latency).

---

## What Happens After 50 Days

The Divergence Log will have enough events to assess:
- Institutional AI win rate on divergent days (vs random chance 50%)
- If win rate > 65% → hypothesis supported
- Portfolio Race chart shows whether AI outperforms SPY over time
