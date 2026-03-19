"""
Trading Engine — the main async loop that drives the bot.

Fetches markets, filters them, runs strategies in parallel,
and executes trades through the configured executor.
"""

import asyncio
import time
import logging
from concurrent.futures import ThreadPoolExecutor

from config import (
    ENGINE_CYCLE_SECONDS, MAX_MARKETS_PER_CYCLE,
    THREAD_POOL_WORKERS, EXECUTION_MODE,
)
from core.strategy import StrategyRunner
from core.aggregator import SignalAggregator
from core.market_filter import MarketFilter
from data.collector import MarketCollector
from execution.executor import TradeExecutor

logger = logging.getLogger("toolkit.engine")


class TradingEngine:
    """Core trading engine — configurable, async, parallel.

    The engine runs a continuous loop:
        1. Fetch active markets from the Polymarket API
        2. Filter markets (price, volume, liquidity)
        3. Analyze each market in parallel using ThreadPoolExecutor
        4. Aggregate signals from all strategies
        5. Execute trades that exceed the minimum edge threshold

    Usage:
        engine = TradingEngine(strategies=[MyStrategy()])
        asyncio.run(engine.start())
    """

    def __init__(self, strategies=None, mode=None):
        self.mode = mode or EXECUTION_MODE
        self.running = False
        self.cycle_count = 0

        # Components
        self.collector = MarketCollector()
        self.market_filter = MarketFilter()
        self.strategy_runner = StrategyRunner(strategies or [])
        self.aggregator = SignalAggregator()
        self.executor = TradeExecutor(mode=self.mode)
        self.ws_client = None

        # Thread pool for parallel market analysis
        self._pool = ThreadPoolExecutor(max_workers=THREAD_POOL_WORKERS)

        logger.info(
            f"TradingEngine initialized | mode={self.mode} | "
            f"strategies={len(self.strategy_runner.strategies)} | "
            f"workers={THREAD_POOL_WORKERS}"
        )

    async def start(self):
        """Start the main trading loop."""
        self.running = True
        logger.info("=" * 50)
        logger.info("  TRADING ENGINE STARTED")
        logger.info("=" * 50)

        # Optionally start WebSocket in background
        try:
            from data.websocket import MarketStream
            self.ws_client = MarketStream(self._on_ws_message)
            asyncio.create_task(self.ws_client.connect())
            logger.info("WebSocket stream started")
        except Exception as e:
            logger.warning(f"WebSocket unavailable: {e}")

        while self.running:
            try:
                await self._run_cycle()
            except Exception as e:
                logger.error(f"Cycle error: {e}")

            await asyncio.sleep(ENGINE_CYCLE_SECONDS)

    async def stop(self):
        """Stop the trading loop."""
        self.running = False
        logger.info("Trading engine stopped")

    async def _run_cycle(self):
        """Execute one full trading cycle."""
        start = time.time()
        self.cycle_count += 1

        # 1. Fetch markets
        markets = self.collector.get_markets(limit=MAX_MARKETS_PER_CYCLE)
        if not markets:
            logger.debug("No markets fetched")
            return

        # 2. Filter
        filtered = self.market_filter.apply(markets)
        logger.info(
            f"Cycle {self.cycle_count} | "
            f"Fetched: {len(markets)} | Filtered: {len(filtered)}"
        )

        if not filtered:
            return

        # 3. Update WebSocket subscriptions
        if self.ws_client:
            token_ids = []
            for m in filtered:
                ids = m.get("clobTokenIds") or m.get("clob_token_ids") or []
                token_ids.extend(ids)
            if token_ids:
                await self.ws_client.resubscribe(token_ids)

        # 4. Analyze markets in parallel
        loop = asyncio.get_running_loop()
        tasks = [
            loop.run_in_executor(self._pool, self._analyze_market, market)
            for market in filtered
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # 5. Execute trades
        trades_this_cycle = 0
        for result in results:
            if isinstance(result, Exception):
                continue
            if result and result.get("should_trade"):
                trade = self.executor.execute_signal(result)
                if trade:
                    trades_this_cycle += 1

        elapsed = time.time() - start
        logger.info(
            f"Cycle {self.cycle_count} complete | "
            f"{trades_this_cycle} trades | {elapsed:.2f}s"
        )

    def _analyze_market(self, market):
        """Analyze a single market — runs in thread pool.

        Returns a dict with edge, signals, and trade recommendation.
        """
        try:
            market_id = market.get("id", "")
            price = market.get("price", 0)
            question = market.get("question", "")

            # Build market state for strategies
            market_state = {
                "id": market_id,
                "question": question,
                "price": price,
                "volume": market.get("volume", 0),
                "liquidity": market.get("liquidity", 0),
                "market": market,
            }

            # Fetch orderbook if token ID available
            clob_ids = market.get("clobTokenIds") or market.get("clob_token_ids") or []
            if clob_ids:
                try:
                    from data.orderbook import fetch_orderbook
                    ob = fetch_orderbook(clob_ids[0])
                    market_state["orderbook"] = ob
                except Exception:
                    market_state["orderbook"] = {}

            # Run all strategies
            signals = self.strategy_runner.run_all(market_state)

            # Aggregate signals into final edge
            edge = self.aggregator.combine(signals)

            return {
                "id": market_id,
                "question": question,
                "price": price,
                "edge": edge,
                "signals": signals,
                "should_trade": abs(edge) > self.executor.min_edge,
                "market": market,
            }

        except Exception as e:
            logger.debug(f"Analysis failed for {market.get('question', '')[:40]}: {e}")
            return None

    async def _on_ws_message(self, data):
        """Handle incoming WebSocket messages."""
        # Override in subclass for custom handling
        pass

    def get_status(self):
        """Get engine status for display."""
        return {
            "running": self.running,
            "cycle_count": self.cycle_count,
            "mode": self.mode,
            "strategies": len(self.strategy_runner.strategies),
            "executor": self.executor.get_status(),
        }
