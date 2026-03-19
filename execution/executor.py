"""
Trade Executor — unified execution interface.

Routes trades to Paper or Live mode based on configuration.
Handles decision → sizing → cooldown → execute → log pipeline.
"""

import time
import threading
import logging
from datetime import datetime, timezone
from typing import Dict, Any, Optional, Callable, List

from config import (
    MIN_EDGE, TRADE_COOLDOWN, MAX_DAILY_TRADES,
    MAX_OPEN_POSITIONS, BANKROLL, EXECUTION_MODE,
)
from execution.risk import kelly_size

logger = logging.getLogger("toolkit.executor")


class TradeExecutor:
    """Unified trade executor — paper or live mode.

    Architecture:
        Trading Engine
              │
              ▼
        TradeExecutor
           ├── PaperTrader  (simulation)
           └── LiveTrader   (Polymarket CLOB API)

    Usage:
        executor = TradeExecutor(mode="paper")
        executor.execute_signal(analysis_result)
    """

    def __init__(self, mode: str = None):
        self.mode = mode or EXECUTION_MODE
        self.min_edge = MIN_EDGE
        self.session_trades = 0
        self._last_trade_time: Dict[str, float] = {}
        self._trade_callbacks: List[Callable] = []
        self._lock = threading.Lock()

        if self.mode == "paper":
            from execution.paper_trader import PaperTrader
            self.trader = PaperTrader(starting_balance=BANKROLL)
            logger.info(f"TradeExecutor: PAPER mode (${BANKROLL:.0f})")
        else:
            from execution.live_trader import LiveTrader
            self.trader = LiveTrader()
            logger.info("TradeExecutor: LIVE mode")

    def on_trade(self, callback: Callable):
        """Register a callback for trade notifications."""
        self._trade_callbacks.append(callback)

    def execute_signal(self, analysis: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Execute a trade based on analysis results.

        Args:
            analysis: dict with id, question, price, edge, market, signals

        Returns:
            Trade record dict, or None if no trade
        """
        if not analysis:
            return None

        market_id = analysis.get("id", "")
        question = analysis.get("question", "")
        price = analysis.get("price", 0)
        edge = analysis.get("edge", 0)
        market = analysis.get("market", {})

        # Get token ID
        clob_ids = market.get("clobTokenIds") or market.get("clob_token_ids") or []
        token_id = clob_ids[0] if clob_ids else ""
        if not token_id:
            return None

        # 1. Edge check
        if abs(edge) < self.min_edge:
            return None

        # 2. Cooldown
        now = time.time()
        if now - self._last_trade_time.get(market_id, 0) < TRADE_COOLDOWN:
            return None

        # 3. Daily limit
        if self.session_trades >= MAX_DAILY_TRADES:
            return None

        # 4. Position limit
        if self.mode == "paper" and self.trader.get_position_count() >= MAX_OPEN_POSITIONS:
            return None

        # 5. Position sizing
        equity = self._get_balance()
        size = kelly_size(equity, abs(edge))
        size = max(size, 5)  # min $5
        size = min(size, equity * 0.02)  # max 2% per trade

        if size < 5 or equity < size:
            return None

        # 6. Execute
        side = "buy" if edge > 0 else "sell"

        with self._lock:
            try:
                if side == "buy":
                    result = self.trader.buy(token_id, price, size, question)
                else:
                    result = self.trader.sell(token_id, price, size, question)
            except Exception as e:
                logger.error(f"Execution failed: {e}")
                return None

        # 7. Record
        self._last_trade_time[market_id] = now
        self.session_trades += 1

        record = {
            "market_id": market_id,
            "question": question,
            "token_id": token_id,
            "side": side.upper(),
            "price": round(price, 4),
            "size": round(size, 2),
            "edge": round(edge, 4),
            "mode": self.mode,
            "equity_after": round(self._get_balance(), 2),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

        for cb in self._trade_callbacks:
            try:
                cb(record)
            except Exception:
                pass

        logger.info(
            f"[{self.mode.upper()}] {side.upper()} {question[:50]} | "
            f"${size:.2f} @ {price:.3f} | edge={edge:.3f}"
        )
        return record

    def _get_balance(self) -> float:
        if self.mode == "paper":
            return self.trader.get_balance()
        return BANKROLL

    def get_status(self) -> Dict[str, Any]:
        status = {
            "mode": self.mode,
            "session_trades": self.session_trades,
            "balance": round(self._get_balance(), 2),
        }
        if self.mode == "paper":
            status["cash"] = self.trader.get_cash()
            status["pnl"] = self.trader.get_pnl()
            status["open_positions"] = self.trader.get_position_count()
            status["win_rate"] = self.trader.get_win_rate()
        return status

    def get_positions(self) -> Dict:
        if self.mode == "paper":
            return self.trader.get_positions()
        return {}

    def get_summary(self) -> str:
        if self.mode == "paper":
            return self.trader.get_summary()
        return f"LIVE MODE | Trades: {self.session_trades} | Balance: ${BANKROLL:.2f}"
