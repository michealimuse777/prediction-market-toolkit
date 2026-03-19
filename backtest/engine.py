"""
Backtest Engine — offline strategy evaluation.

Replays historical market data through the strategy pipeline
and simulates trades to evaluate performance.
"""

import logging
from typing import List, Dict, Any, Optional

from core.strategy import BaseStrategy, StrategyRunner
from core.aggregator import SignalAggregator
from backtest.simulator import PortfolioSimulator
from backtest.replay import MarketReplay

logger = logging.getLogger("toolkit.backtest")


class BacktestEngine:
    """Run strategies against historical data.

    Usage:
        engine = BacktestEngine(strategies=[MyStrategy()])
        engine.run(data_path="data/snapshots.db")
        print(engine.get_results())
    """

    def __init__(
        self,
        strategies: List[BaseStrategy] = None,
        starting_balance: float = 10000,
        min_edge: float = 0.05,
    ):
        self.runner = StrategyRunner(strategies or [])
        self.aggregator = SignalAggregator()
        self.portfolio = PortfolioSimulator(starting_balance=starting_balance)
        self.min_edge = min_edge
        self.results = {}

    def run(self, data_path: str = "data/snapshots.db", limit: int = 50000):
        """Run the backtest.

        Args:
            data_path: Path to SQLite snapshot database
            limit: Maximum rows to process
        """
        replay = MarketReplay(db_path=data_path)
        ticks = 0
        trades = 0

        logger.info(f"Starting backtest | strategies={len(self.runner.strategies)}")

        for timestamp, markets in replay.get_ticks(limit=limit):
            # Update prices for open positions
            self.portfolio.update_prices(markets)

            # Analyze each market
            for market in markets:
                if market["id"] in self.portfolio.positions:
                    continue

                state = {
                    "id": market["id"],
                    "question": market.get("question", ""),
                    "price": market["price"],
                    "volume": market.get("volume", 0),
                    "liquidity": market.get("liquidity", 0),
                    "market": market,
                }

                signals = self.runner.run_all(state)
                edge = self.aggregator.combine(signals)

                if abs(edge) > self.min_edge:
                    side = "yes" if edge > 0 else "no"
                    size = min(50 + abs(edge) * 500, 200)
                    self.portfolio.execute_trade(market, side, size, edge)
                    trades += 1

            ticks += 1
            if ticks % 500 == 0:
                status = self.portfolio.get_status()
                logger.info(
                    f"Tick {ticks} | {timestamp} | "
                    f"Open: {len(self.portfolio.positions)} | "
                    f"P&L: ${status['pnl']:+.2f}"
                )

        self.results = {
            "ticks_processed": ticks,
            "trades_executed": trades,
            "open_positions": len(self.portfolio.positions),
            **self.portfolio.get_status(),
        }

        logger.info("=" * 50)
        logger.info("  BACKTEST COMPLETE")
        logger.info("=" * 50)
        for k, v in self.results.items():
            logger.info(f"  {k}: {v}")

        return self.results

    def get_results(self) -> Dict[str, Any]:
        return self.results
