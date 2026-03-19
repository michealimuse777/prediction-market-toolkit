"""
Momentum Strategy — trades based on price direction.

A simple example strategy that buys when price is trending up
and sells when trending down.
"""

from core.strategy import BaseStrategy, Signal


class MomentumStrategy(BaseStrategy):
    """Simple momentum strategy — follow the trend.

    Compares the current price to historical average to detect
    directional movement. Produces a signal proportional to
    the rate of change.

    Requires at least 5 historical data points to generate signal.
    """

    name = "momentum"
    weight = 1.0

    def __init__(self, lookback: int = 5, threshold: float = 0.02):
        self.lookback = lookback
        self.threshold = threshold

    def generate_signal(self, market_state):
        price = market_state.get("price", 0)
        history = market_state.get("price_history", [])

        if len(history) < self.lookback:
            return Signal.neutral(self.name)

        # Calculate simple rate of change
        recent = history[-self.lookback:]
        avg = sum(recent) / len(recent)

        if avg == 0:
            return Signal.neutral(self.name)

        roc = (price - avg) / avg

        # Only signal if above threshold
        if abs(roc) < self.threshold:
            return Signal.neutral(self.name)

        # Confidence scales with magnitude
        confidence = min(abs(roc) * 5, 1.0)

        return Signal.from_value(
            self.name,
            value=max(-1, min(1, roc * 5)),
            confidence=confidence,
        )
