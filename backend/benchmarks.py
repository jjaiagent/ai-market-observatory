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


def update_random(session: Session, run_date: date, prices: dict) -> None:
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
    prices: dict,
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
