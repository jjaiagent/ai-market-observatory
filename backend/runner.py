import logging
from datetime import date
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from backend.models import DailyRun, Analysis, ModeEnum, Portfolio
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
        current_prices: dict = {}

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
                retail_portfolio = session.query(Portfolio).filter_by(name="retail_ai").first()
                inst_portfolio = session.query(Portfolio).filter_by(name="institutional_ai").first()

                if retail_portfolio:
                    execute_trade(session, retail_portfolio, ticker, retail["signal"],
                                  price=stock_data["price"], confidence=retail["confidence"])
                if inst_portfolio:
                    execute_trade(session, inst_portfolio, ticker, inst["signal"],
                                  price=stock_data["price"], confidence=inst["confidence"])

            session.commit()

            # Snapshots for AI portfolios
            for name in ["retail_ai", "institutional_ai"]:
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
