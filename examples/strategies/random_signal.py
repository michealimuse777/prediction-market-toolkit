"""
Random Strategy — placeholder for testing.

Generates random signals. Useful for verifying the pipeline
works end-to-end before building real strategies.
"""

import random
from core.strategy import BaseStrategy, Signal


class RandomStrategy(BaseStrategy):
    """Random signal generator — for testing only.

    Produces random buy/sell signals with random confidence.
    Useful for verifying the full pipeline works.
    """

    name = "random"
    weight = 0.5

    def generate_signal(self, market_state):
        value = random.uniform(-0.5, 0.5)
        confidence = random.uniform(0.1, 0.4)

        return Signal.from_value(
            self.name,
            value=value,
            confidence=confidence,
        )
