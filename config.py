"""
Configuration for Prediction Market Toolkit.

All settings are loaded from environment variables with sensible defaults.
Copy .env.example to .env and fill in your values.
"""

import os
from dotenv import load_dotenv

load_dotenv()

# ─── Polymarket APIs ───────────────────────────────────────────────
POLYMARKET_HOST = os.getenv("POLYMARKET_HOST", "https://clob.polymarket.com")
GAMMA_API = os.getenv("GAMMA_API", "https://gamma-api.polymarket.com")
DATA_API = os.getenv("DATA_API", "https://data-api.polymarket.com")
WS_URL = "wss://ws-subscriptions-clob.polymarket.com/ws/market"

# ─── Authentication ───────────────────────────────────────────────
PRIVATE_KEY = os.getenv("PRIVATE_KEY", "")
POLYMARKET_API_KEY = os.getenv("POLYMARKET_API_KEY", "")
POLYMARKET_SECRET = os.getenv("POLYMARKET_SECRET", "")
POLYMARKET_PASSPHRASE = os.getenv("POLYMARKET_PASSPHRASE", "")

# ─── Trading ───────────────────────────────────────────────────────
BANKROLL = float(os.getenv("BANKROLL", "10000"))
MAX_RISK_PER_TRADE = float(os.getenv("MAX_RISK_PER_TRADE", "0.05"))
EXECUTION_MODE = os.getenv("EXECUTION_MODE", "paper")  # "paper" or "live"
MIN_EDGE = float(os.getenv("MIN_EDGE", "0.05"))  # 5% minimum edge
TRADE_COOLDOWN = int(os.getenv("TRADE_COOLDOWN", "60"))
MAX_DAILY_TRADES = int(os.getenv("MAX_DAILY_TRADES", "50"))

# ─── Position Limits ──────────────────────────────────────────────
MAX_OPEN_POSITIONS = int(os.getenv("MAX_OPEN_POSITIONS", "10"))
MAX_HOLD_HOURS = int(os.getenv("MAX_HOLD_HOURS", "24"))

# ─── Market Filters ───────────────────────────────────────────────
MIN_PRICE = float(os.getenv("MIN_PRICE", "0.05"))
MAX_PRICE = float(os.getenv("MAX_PRICE", "0.95"))
MIN_VOLUME = float(os.getenv("MIN_VOLUME", "500"))
MIN_LIQUIDITY = float(os.getenv("MIN_LIQUIDITY", "1000"))

# ─── Telegram ──────────────────────────────────────────────────────
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

# ─── Database ──────────────────────────────────────────────────────
DATABASE_PATH = os.getenv("DATABASE_PATH", "data/trades.db")

# ─── Engine ────────────────────────────────────────────────────────
ENGINE_CYCLE_SECONDS = int(os.getenv("ENGINE_CYCLE_SECONDS", "10"))
MAX_MARKETS_PER_CYCLE = int(os.getenv("MAX_MARKETS_PER_CYCLE", "50"))
THREAD_POOL_WORKERS = int(os.getenv("THREAD_POOL_WORKERS", "8"))
