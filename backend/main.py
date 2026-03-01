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

@app.get("/api/portfolio/comparison")
def portfolio_comparison(db: Session = Depends(get_db)):
    names = ["retail_ai", "institutional_ai", "spy", "random", "momentum"]
    portfolios = []
    for name in names:
        summary = get_portfolio_summary(db, name)
        if summary:
            portfolios.append(summary)
    return {"portfolios": portfolios}


@app.get("/api/portfolio/{name}")
def portfolio_detail(name: str, db: Session = Depends(get_db)):
    return get_portfolio_summary(db, name)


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
