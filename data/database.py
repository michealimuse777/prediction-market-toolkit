"""
Database — simple SQLite storage for trades and signals.

Provides logging for trade execution and signal caching.
Can be replaced with PostgreSQL, Redis, or any backend.
"""

import sqlite3
import os
import logging
from datetime import datetime, timezone
from typing import List, Dict, Any

from config import DATABASE_PATH

logger = logging.getLogger("toolkit.database")

_conn = None


def get_connection():
    """Get or create the SQLite connection."""
    global _conn
    if _conn is None:
        os.makedirs(os.path.dirname(DATABASE_PATH) or ".", exist_ok=True)
        _conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        _conn.row_factory = sqlite3.Row
        init_db()
    return _conn


def init_db():
    """Create tables if they don't exist."""
    conn = get_connection()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS trades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            market_id TEXT,
            question TEXT,
            token_id TEXT,
            side TEXT,
            size REAL,
            price REAL,
            edge REAL,
            strategy TEXT,
            pnl REAL DEFAULT 0,
            mode TEXT,
            timestamp TEXT
        );

        CREATE TABLE IF NOT EXISTS signals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            market_id TEXT,
            strategy TEXT,
            value REAL,
            confidence REAL,
            timestamp TEXT
        );
    """)
    conn.commit()
    logger.info("Database initialized")


def log_trade(
    market_id: str,
    question: str,
    token_id: str,
    side: str,
    size: float,
    price: float,
    edge: float = 0,
    strategy: str = "",
    pnl: float = 0,
    mode: str = "paper",
):
    """Log a trade execution."""
    conn = get_connection()
    conn.execute(
        """INSERT INTO trades
           (market_id, question, token_id, side, size, price, edge, strategy, pnl, mode, timestamp)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            market_id, question, token_id, side, size, price,
            edge, strategy, pnl, mode,
            datetime.now(timezone.utc).isoformat(),
        ),
    )
    conn.commit()


def log_signal(market_id: str, strategy: str, value: float, confidence: float = 0):
    """Log a strategy signal."""
    conn = get_connection()
    conn.execute(
        """INSERT INTO signals (market_id, strategy, value, confidence, timestamp)
           VALUES (?, ?, ?, ?, ?)""",
        (market_id, strategy, value, confidence, datetime.now(timezone.utc).isoformat()),
    )
    conn.commit()


def get_trade_history(limit: int = 50) -> List[Dict[str, Any]]:
    """Get recent trade history."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM trades ORDER BY id DESC LIMIT ?", (limit,)
    ).fetchall()
    return [dict(r) for r in rows]


def get_trade_count() -> int:
    """Get total number of trades."""
    conn = get_connection()
    row = conn.execute("SELECT COUNT(*) FROM trades").fetchone()
    return row[0] if row else 0
