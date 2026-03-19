"""
Strategy Framework — pluggable strategy system.

Provides the base class and runner for implementing custom trading strategies.
Strategies produce signals that get aggregated by the SignalAggregator.
"""

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional

logger = logging.getLogger("toolkit.strategy")


@dataclass
class Signal:
    """A trading signal produced by a strategy.

    Attributes:
        name: Strategy name that produced this signal
        direction: "long", "short", or "neutral"
        confidence: Signal strength from 0.0 to 1.0
        value: Raw signal value from -1.0 (strong short) to +1.0 (strong long)
        metadata: Optional extra data (reason, features, etc.)
    """
    name: str
    direction: str  # "long", "short", "neutral"
    confidence: float  # 0.0 to 1.0
    value: float  # -1.0 to 1.0
    metadata: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def neutral(cls, name: str) -> "Signal":
        return cls(name=name, direction="neutral", confidence=0.0, value=0.0)

    @classmethod
    def from_value(cls, name: str, value: float, confidence: float = 0.5) -> "Signal":
        direction = "long" if value > 0 else "short" if value < 0 else "neutral"
        return cls(
            name=name,
            direction=direction,
            confidence=min(abs(confidence), 1.0),
            value=max(-1.0, min(1.0, value)),
        )


class BaseStrategy(ABC):
    """Abstract base class for all trading strategies.

    To create a custom strategy, subclass this and implement `generate_signal`.

    Example:
        class MyMomentumStrategy(BaseStrategy):
            name = "momentum"
            def generate_signal(self, market_state):
                price = market_state["price"]
                # ... your logic here ...
                return Signal.from_value("momentum", edge, confidence=0.7)
    """

    name: str = "base"
    weight: float = 1.0  # Default weight in aggregation

    @abstractmethod
    def generate_signal(self, market_state: Dict[str, Any]) -> Signal:
        """Produce a trading signal for the given market.

        Args:
            market_state: dict containing at minimum:
                - id: market identifier
                - question: market question text
                - price: current YES price (0-1)
                - volume: trading volume
                - liquidity: available liquidity
                - market: raw market data dict
                - orderbook: (optional) orderbook data

        Returns:
            Signal with direction, confidence, and value
        """
        pass

    def __repr__(self):
        return f"<{self.__class__.__name__} name={self.name} weight={self.weight}>"


class StrategyRunner:
    """Orchestrates execution of multiple strategies against a market.

    Runs each strategy independently — one failure doesn't crash the pipeline.

    Usage:
        runner = StrategyRunner([MomentumStrategy(), ArbitrageStrategy()])
        signals = runner.run_all(market_state)
    """

    def __init__(self, strategies: List[BaseStrategy] = None):
        self.strategies = strategies or []

    def add_strategy(self, strategy: BaseStrategy):
        """Register a new strategy."""
        self.strategies.append(strategy)
        logger.info(f"Strategy registered: {strategy.name}")

    def remove_strategy(self, name: str):
        """Remove a strategy by name."""
        self.strategies = [s for s in self.strategies if s.name != name]

    def run_all(self, market_state: Dict[str, Any]) -> List[Signal]:
        """Run every registered strategy against a market.

        Each strategy is wrapped in try/except so one failure
        doesn't prevent other strategies from executing.

        Returns:
            List of Signal objects from all strategies
        """
        signals = []

        for strategy in self.strategies:
            try:
                signal = strategy.generate_signal(market_state)
                if signal:
                    signals.append(signal)
            except Exception as e:
                logger.debug(f"Strategy {strategy.name} failed: {e}")
                signals.append(Signal.neutral(strategy.name))

        return signals

    def get_strategy_names(self) -> List[str]:
        """Get names of all registered strategies."""
        return [s.name for s in self.strategies]
