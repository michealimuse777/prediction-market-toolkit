"""
Mean Reversion Strategy — bets that extreme prices revert to center.

Markets priced far from 50% tend to drift back unless there's
a fundamental reason for the deviation.
"""

from core.strategy import BaseStrategy, Signal


class MeanReversionStrategy(BaseStrategy):
    """Mean reversion — buy low, sell high.

    The further a market price deviates from 0.50, the stronger
    the signal to trade in the opposite direction.

    Best suited for markets without clear catalysts.
    """

    name = "mean_reversion"
    weight = 1.0

    def __init__(self, center: float = 0.50, dead_zone: float = 0.10):
        self.center = center
        self.dead_zone = dead_zone  # No signal within this range of center

    def generate_signal(self, market_state):
        price = market_state.get("price", 0)

        # Distance from center
        deviation = self.center - price  # Positive = price below center

        # Dead zone — no signal when close to 50%
        if abs(deviation) < self.dead_zone:
            return Signal.neutral(self.name)

        # Signal strength scales with distance from center
        value = deviation * 2  # Scale up
        confidence = min(abs(deviation) * 2, 1.0)

        return Signal.from_value(
            self.name,
            value=max(-1, min(1, value)),
            confidence=confidence,
        )
