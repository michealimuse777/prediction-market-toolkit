"""
Paper Trader — simulates trades without real money.

Tracks virtual balance, open positions, and calculates P&L.
Uses the same interface as the live trader so the engine
doesn't care which mode is running.
"""

import logging
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional

logger = logging.getLogger("toolkit.paper_trader")


class PaperTrader:
    """Simulated trading with virtual balance tracking.

    Features:
        - Virtual cash management
        - Position tracking with entry prices
        - Realized and unrealized P&L
        - Win rate tracking
        - Full trade log

    Usage:
        trader = PaperTrader(starting_balance=10000)
        trader.buy("token_abc", 0.65, 100)
        print(trader.get_summary())
    """

    def __init__(self, starting_balance: float = 10000):
        self.starting_balance = starting_balance
        self.cash = starting_balance
        self.positions: Dict[str, Dict[str, Any]] = {}
        self.trade_log: List[Dict[str, Any]] = []
        self.total_trades = 0
        self.winning_trades = 0

    def buy(self, token_id: str, price: float, size: float,
            market_name: str = "", strategy: str = "") -> Dict[str, Any]:
        """Simulate a buy (YES) order."""
        cost = price * size

        if self.cash < cost:
            logger.warning(f"Insufficient cash: ${self.cash:.2f} < ${cost:.2f}")
            return {"status": "rejected", "reason": "insufficient_cash"}

        self.cash -= cost
        self.total_trades += 1

        self.positions[token_id] = {
            "side": "buy",
            "size": size,
            "entry_price": price,
            "cost": cost,
            "question": market_name,
            "strategy": strategy,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

        record = self._make_record(
            market_name, token_id, "buy", size, price, cost, strategy
        )
        self.trade_log.append(record)

        logger.info(
            f"[PAPER] BUY YES | {market_name[:45]} | "
            f"${size:.2f} @ {price:.3f} | Cash: ${self.cash:.2f}"
        )
        return {"status": "simulated", "trade": record}

    def sell(self, token_id: str, price: float, size: float,
             market_name: str = "", strategy: str = "") -> Dict[str, Any]:
        """Simulate closing a position or betting NO."""
        # Close existing YES position
        if token_id in self.positions and self.positions[token_id]["side"] == "buy":
            revenue = price * size
            self.cash += revenue
            self.total_trades += 1

            pos = self.positions[token_id]
            pnl = revenue - pos["cost"]
            if pnl > 0:
                self.winning_trades += 1

            del self.positions[token_id]

            record = self._make_record(
                market_name, token_id, "close", size, price, revenue, strategy, pnl
            )
            self.trade_log.append(record)

            logger.info(
                f"[PAPER] CLOSE | {market_name[:45]} | "
                f"PnL: ${pnl:+.2f} | Cash: ${self.cash:.2f}"
            )
            return {"status": "simulated", "trade": record}

        # Open new NO position
        no_price = 1.0 - price
        cost = no_price * size

        if self.cash < cost:
            return {"status": "rejected", "reason": "insufficient_cash"}

        self.cash -= cost
        self.total_trades += 1

        self.positions[token_id] = {
            "side": "sell",
            "size": size,
            "entry_price": no_price,
            "cost": cost,
            "question": market_name,
            "strategy": strategy,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

        record = self._make_record(
            market_name, token_id, "sell", size, no_price, cost, strategy
        )
        self.trade_log.append(record)

        logger.info(
            f"[PAPER] BUY NO | {market_name[:45]} | "
            f"${size:.2f} @ {no_price:.3f} | Cash: ${self.cash:.2f}"
        )
        return {"status": "simulated", "trade": record}

    def get_balance(self) -> float:
        """Get total equity (cash + positions at cost)."""
        return self.get_equity()

    def get_cash(self) -> float:
        return self.cash

    def get_equity(self, current_prices: Dict[str, float] = None) -> float:
        """Get total portfolio value."""
        value = self.cash
        for token_id, pos in self.positions.items():
            if current_prices and token_id in current_prices:
                p = current_prices[token_id]
                if pos["side"] == "sell":
                    p = 1.0 - p
                value += pos["size"] * p
            else:
                value += pos["cost"]
        return value

    def get_positions(self) -> Dict:
        return dict(self.positions)

    def get_position_count(self) -> int:
        return len(self.positions)

    def get_pnl(self) -> float:
        """Get total realized P&L."""
        return round(
            sum(t.get("pnl", 0) for t in self.trade_log if t.get("side") == "close"),
            2,
        )

    def get_unrealized_pnl(self, current_prices: Dict[str, float] = None) -> float:
        """Calculate unrealized P&L."""
        if not current_prices:
            return 0.0
        unrealized = 0.0
        for token_id, pos in self.positions.items():
            if token_id in current_prices:
                p = current_prices[token_id]
                if pos["side"] == "sell":
                    p = 1.0 - p
                unrealized += (p - pos["entry_price"]) * pos["size"]
        return round(unrealized, 2)

    def get_win_rate(self) -> float:
        closed = sum(1 for t in self.trade_log if t.get("side") == "close")
        if closed == 0:
            return 0.0
        return round((self.winning_trades / closed) * 100, 1)

    def get_trade_log(self, limit: int = 20) -> List[Dict]:
        return self.trade_log[-limit:]

    def get_summary(self) -> str:
        equity = self.get_equity()
        pnl = self.get_pnl()
        open_cost = sum(p["cost"] for p in self.positions.values())
        return (
            f"=== PAPER TRADING ===\n"
            f"Cash:       ${self.cash:.2f}\n"
            f"Positions:  ${open_cost:.2f} ({len(self.positions)} open)\n"
            f"Equity:     ${equity:.2f}\n"
            f"P&L:        ${pnl:+.2f}\n"
            f"Win Rate:   {self.get_win_rate():.1f}%\n"
            f"Trades:     {self.total_trades}"
        )

    def _make_record(self, market, token_id, side, size, price, cost,
                     strategy="", pnl=0):
        return {
            "id": self.total_trades,
            "market": market,
            "token_id": token_id,
            "side": side,
            "size": size,
            "price": price,
            "cost": cost,
            "pnl": pnl,
            "strategy": strategy,
            "cash_after": self.cash,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "mode": "paper",
        }
