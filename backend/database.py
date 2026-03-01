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
