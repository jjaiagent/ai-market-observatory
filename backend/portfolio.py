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
    current_prices: dict,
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
