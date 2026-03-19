"""
Market Replay — streams historical data from SQLite.

Yields grouped market snapshots by timestamp so the backtester
can simulate real-time data flow.
"""

import os
import logging
from typing import Generator, Tuple, List, Dict, Any

logger = logging.getLogger("toolkit.replay")


class MarketReplay:
    """Replays historical market snapshots from SQLite.

    Usage:
        replay = MarketReplay("data/snapshots.db")
        for timestamp, markets in replay.get_ticks():
            for m in markets:
                print(m["question"], m["price"])
    """

    def __init__(self, db_path: str = "data/snapshots.db"):
        self.db_path = db_path

    def get_ticks(self, limit: int = 100000) -> Generator:
        """Yield (timestamp, markets) grouped by snapshot time.

        Args:
            limit: Max rows to read from database

        Yields:
            (timestamp_str, List[market_dict])
        """
        if not os.path.exists(self.db_path):
            logger.error(f"Snapshot DB not found: {self.db_path}")
            return

        try:
            import sqlite3
            import pandas as pd

            conn = sqlite3.connect(self.db_path)
            df = pd.read_sql_query(
                f"SELECT * FROM snapshots ORDER BY timestamp LIMIT {limit}",
                conn,
            )

            for timestamp, group in df.groupby("timestamp"):
                markets = []
                for _, row in group.iterrows():
                    markets.append({
                        "id": row.get("market_id", ""),
                        "question": row.get("question", ""),
                        "price": float(row.get("yes_price", 0)),
                        "volume": float(row.get("volume", 0)),
                        "liquidity": float(row.get("liquidity", 0)),
                        "category": row.get("category", ""),
                        "_timestamp": timestamp,
                    })
                yield timestamp, markets

            conn.close()

        except ImportError:
            logger.error("pandas is required for replay: pip install pandas")
        except Exception as e:
            logger.error(f"Replay error: {e}")
