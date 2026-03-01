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
