"""
Portfolio Simulator — tracks positions and P&L during backtesting.
"""

import logging
from datetime import datetime, timezone
from typing import Dict, Any, List

logger = logging.getLogger("toolkit.simulator")


class PortfolioSimulator:
    """Simulates a portfolio during backtesting.

    Tracks positions, balance, and trade log.
    """

    def __init__(self, starting_balance: float = 10000):
        self.starting_balance = starting_balance
        self.cash = starting_balance
        self.positions: Dict[str, Dict[str, Any]] = {}
        self.trade_log: List[Dict[str, Any]] = []

    def execute_trade(self, market: Dict, side: str, size: float,
                      edge: float, strategy: str = ""):
        """Execute a simulated trade."""
        market_id = market["id"]
        price = market["price"]

        if side == "yes":
            cost = price * size
        else:
            cost = (1 - price) * size

        if self.cash < cost:
            return

        self.cash -= cost
        self.positions[market_id] = {
            "side": side,
            "size": size,
            "entry_price": price if side == "yes" else (1 - price),
            "cost": cost,
            "question": market.get("question", ""),
            "strategy": strategy,
            "current_price": price,
        }

        self.trade_log.append({
            "market_id": market_id,
            "side": side,
            "size": size,
            "price": price,
            "edge": edge,
            "strategy": strategy,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })

    def close_position(self, market_id: str, reason: str = ""):
        """Close an open position at current price."""
        if market_id not in self.positions:
            return

        pos = self.positions[market_id]
        current = pos["current_price"]
        revenue = current * pos["size"] if pos["side"] == "yes" else (1 - current) * pos["size"]
        self.cash += revenue

        pnl = revenue - pos["cost"]
        logger.debug(f"Closed {pos['question'][:30]} | PnL: ${pnl:+.2f} | {reason}")

        del self.positions[market_id]

    def update_prices(self, markets: List[Dict]):
        """Update current prices for open positions."""
        price_map = {m["id"]: m["price"] for m in markets}
        for market_id, pos in self.positions.items():
            if market_id in price_map:
                pos["current_price"] = price_map[market_id]

    def get_status(self) -> Dict[str, Any]:
        open_cost = sum(p["cost"] for p in self.positions.values())
        equity = self.cash + open_cost
        pnl = equity - self.starting_balance
        return {
            "balance": round(equity, 2),
            "cash": round(self.cash, 2),
            "pnl": round(pnl, 2),
            "trades": len(self.trade_log),
            "open_positions": len(self.positions),
        }
