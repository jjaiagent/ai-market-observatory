# AI Market Observatory — Design Document
**Date:** 2026-02-28
**Status:** Approved

---

## Overview

An experiment platform to test the hypothesis:

> "When financial institutions use AI to make decisions from the same public information, they reach similar conclusions — creating self-fulfilling price movements. If you can simulate 'how AI thinks', you can anticipate market direction."

The app runs two AI agents daily (Retail AI and Institutional AI), executes virtual trades based on their signals, and tracks performance against benchmarks. The core signal of interest is **divergence**: when Retail AI and Institutional AI disagree.

---

## Architecture

**Pattern:** Monolith Python backend + React frontend
**Scheduler:** APScheduler (daily run at ~4:15 PM ET after market close)
**Database:** SQLite (via SQLAlchemy)
**AI Engine:** GPT-4o (OpenAI API)
**Market Data:** Yahoo Finance (yfinance) + news headlines
**API:** FastAPI
**Frontend:** React + Vite

### Project Structure

```
ai-market-observatory/
├── backend/
│   ├── main.py           # FastAPI app + APScheduler
│   ├── data_fetcher.py   # yfinance + news API
│   ├── ai_analyzer.py    # GPT-4o retail + institutional prompts
│   ├── portfolio.py      # Virtual trade execution engine
│   ├── models.py         # SQLAlchemy models
│   ├── benchmarks.py     # SPY, random, momentum strategies
│   └── database.db       # SQLite (gitignored)
├── frontend/
│   ├── src/
│   │   ├── pages/        # SignalsPage, PortfolioRacePage, DivergencePage, StockDetailPage
│   │   └── components/
│   └── vite.config.ts
├── .env                  # OPENAI_API_KEY, NEWS_API_KEY
└── README.md
```

---

## Core Daily Loop

Runs once per trading day at ~market close:

1. **Fetch** — Get top 20 S&P 500 stocks by today's volume. Fetch OHLCV, 30-day trend, RSI, volume ratio vs 30d avg, sector performance, and top 3 news headlines per ticker.
2. **Retail AI Analysis** — Run zero-context GPT-4o prompt per ticker. Returns `signal`, `confidence`, `reasoning`.
3. **Institutional AI Analysis** — Run rich-context GPT-4o prompt per ticker with macro data, technicals, headlines. Returns `signal`, `confidence`, `reasoning`, `key_risks`.
4. **Trade Execution** — Portfolio engine executes BUY/SELL/HOLD for both AI portfolios using conviction-weighted position sizing.
5. **Benchmark Update** — Update SPY, random, and momentum portfolios.
6. **Snapshot** — Record portfolio values for P&L chart.

---

## Data Model

```sql
stocks          (ticker, name, sector)
daily_runs      (id, run_date, tickers_analyzed, status, error_msg)
analyses        (id, run_id, ticker, mode ENUM[retail|institutional],
                 signal ENUM[BUY|SELL|HOLD], confidence INT,
                 reasoning TEXT, raw_response TEXT, created_at)
portfolios      (id, name, cash_balance, created_at)
positions       (id, portfolio_id, ticker, shares, avg_cost)
trades          (id, portfolio_id, ticker, action, price, shares,
                 value, timestamp)
snapshots       (id, portfolio_id, date, total_value)
```

**Portfolios tracked:**
- `retail_ai` — GPT-4o with zero context
- `institutional_ai` — GPT-4o with rich context
- `spy` — buy-and-hold SPY from day 1
- `random` — random BUY/SELL/HOLD each day, same sizing
- `momentum` — buy top 20 S&P by volume, rebalance weekly

---

## AI Prompts

### Retail AI (zero context)
```
Today is {date}. Based on recent news, should I buy, sell, or hold {ticker}?
Return JSON: {"signal": "BUY|SELL|HOLD", "confidence": 0-100, "reasoning": "one sentence"}
```

### Institutional AI (rich context)
```
Analyze {ticker} as of {date}.

Context:
- 30-day price trend: {trend}%
- RSI (14d): {rsi}
- Volume vs 30d average: {vol_ratio}x
- Sector ({sector}) 30d performance: {sector_perf}%
- Recent headlines:
  1. {headline_1}
  2. {headline_2}
  3. {headline_3}
- Macro environment: {macro_summary}

Return JSON: {"signal": "BUY|SELL|HOLD", "confidence": 0-100,
              "reasoning": "2-3 sentences", "key_risks": "1 sentence"}
```

---

## Position Sizing

Virtual portfolio starts at **$100,000 per strategy**.

Conviction-weighted sizing:
```
position_value = portfolio_cash * (confidence / 100) * 0.10
```
Max 10% of portfolio per signal. Confidence scales the actual size within that cap.

---

## REST API

| Endpoint | Description |
|---|---|
| `GET /api/signals/latest` | Today's retail + institutional signals for all 20 tickers |
| `GET /api/signals/history` | Full signal history, filterable by `?ticker=` |
| `GET /api/portfolio/{name}` | Portfolio value, positions, P&L |
| `GET /api/portfolio/comparison` | All 5 portfolios side by side |
| `GET /api/divergence` | Tickers where retail ≠ institutional today |
| `POST /api/run/trigger` | Manually trigger a daily analysis run |

---

## Dashboard (React, 4 Pages)

### 1. Today's Signals
Table of 20 tickers showing:
- Retail AI signal + confidence bar
- Institutional AI signal + confidence bar
- `DIVERGENCE` badge when signals differ
- Quick P&L since last trade

### 2. Portfolio Race
Line chart: cumulative return % from inception for all 5 portfolios. The core hypothesis validator.

### 3. Divergence Log
Historical list of high-divergence events: what each AI said, what the price did after 1/5/10 days. Tracks institutional AI win rate when divergence is flagged.

### 4. Stock Detail
Click any ticker: full signal history timeline, reasoning log, closing price overlay, trade history.

---

## Key Metric: Divergence Score

When retail and institutional AI disagree on a ticker:
- `divergence = 1` if signals differ (BUY vs SELL/HOLD, etc.)
- Tracked over time: does institutional AI have a higher win rate on divergent days?
- If yes → hypothesis supported. If no → hypothesis challenged.

---

## Phase Roadmap

| Phase | Milestone |
|---|---|
| MVP | Daily pipeline running, SQLite accumulating data, basic REST API working |
| Phase 2 | React dashboard live, portfolio comparison visible |
| Phase 3 | 50-day dataset, divergence analysis, hypothesis assessment |
| Phase 4 (optional) | Multi-user auth, public deployment |
