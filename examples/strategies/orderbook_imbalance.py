"""
Orderbook Imbalance Strategy — trades based on buy/sell pressure.

When the orderbook is heavily skewed toward buyers, the price
tends to move up, and vice versa.
"""

from core.strategy import BaseStrategy, Signal


class OrderbookImbalanceStrategy(BaseStrategy):
    """Orderbook imbalance — follow the weight of money.

    Detects when buy-side volume significantly exceeds sell-side
    (or vice versa) and signals in the direction of pressure.
    """

    name = "orderbook_imbalance"
    weight = 1.0

    def __init__(self, threshold: float = 0.15):
        self.threshold = threshold

    def generate_signal(self, market_state):
        orderbook = market_state.get("orderbook", {})
        if not orderbook:
            return Signal.neutral(self.name)

        bids = orderbook.get("bids", [])
        asks = orderbook.get("asks", [])

        bid_vol = sum(float(b.get("size", 0)) for b in bids[:10])
        ask_vol = sum(float(a.get("size", 0)) for a in asks[:10])
        total = bid_vol + ask_vol

        if total == 0:
            return Signal.neutral(self.name)

        imbalance = (bid_vol - ask_vol) / total

        if abs(imbalance) < self.threshold:
            return Signal.neutral(self.name)

        return Signal.from_value(
            self.name,
            value=imbalance,
            confidence=min(abs(imbalance) * 1.5, 1.0),
        )
