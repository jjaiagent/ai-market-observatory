import os
from dotenv import load_dotenv

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./database.db")
DAILY_RUN_HOUR = int(os.getenv("DAILY_RUN_HOUR", "16"))
DAILY_RUN_MINUTE = int(os.getenv("DAILY_RUN_MINUTE", "15"))
VIRTUAL_PORTFOLIO_START = 100_000.0
MAX_POSITION_FRACTION = 0.10
