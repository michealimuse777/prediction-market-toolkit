"""
Simple Bot — minimal example of a working trading bot.

Demonstrates the full pipeline:
    Data → Strategy → Signals → Execution

Usage:
    python examples/simple_bot.py
"""

import sys
import os
import asyncio
import logging

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.engine import TradingEngine
from examples.strategies.momentum import MomentumStrategy
from examples.strategies.mean_reversion import MeanReversionStrategy
from examples.strategies.orderbook_imbalance import OrderbookImbalanceStrategy

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(name)-25s | %(levelname)-7s | %(message)s",
    datefmt="%H:%M:%S",
)

def main():
    """Run a simple trading bot with example strategies."""
    print("=" * 60)
    print("  PREDICTION MARKET TOOLKIT — Simple Bot Demo")
    print("=" * 60)
    print()
    print("  Strategies:")
    print("    • Momentum (price trend following)")
    print("    • Mean Reversion (buy low, sell high)")
    print("    • Orderbook Imbalance (follow buy/sell pressure)")
    print()
    print("  Mode: PAPER (simulated trades)")
    print("  Press Ctrl+C to stop")
    print()

    # Create strategies
    strategies = [
        MomentumStrategy(lookback=5, threshold=0.02),
        MeanReversionStrategy(center=0.50, dead_zone=0.10),
        OrderbookImbalanceStrategy(threshold=0.15),
    ]

    # Create engine
    engine = TradingEngine(strategies=strategies, mode="paper")

    # Register trade callback
    def on_trade(trade):
        print(f"\n  🔔 TRADE: {trade['side']} {trade['question'][:40]}")
        print(f"     Size: ${trade['size']:.2f} | Edge: {trade['edge']:.3f}\n")

    engine.executor.on_trade(on_trade)

    # Run
    try:
        asyncio.run(engine.start())
    except KeyboardInterrupt:
        print("\n\n  Bot stopped by user.")
        print(f"\n{engine.executor.get_summary()}")


if __name__ == "__main__":
    main()
