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
