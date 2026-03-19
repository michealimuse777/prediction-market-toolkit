"""
Market Filter — configurable multi-stage market filtering.

Applies price, volume, liquidity, and status filters to
reduce the market universe to tradeable candidates.
"""

import logging
from typing import List, Dict, Any

from config import MIN_PRICE, MAX_PRICE, MIN_VOLUME, MIN_LIQUIDITY

logger = logging.getLogger("toolkit.filter")


class MarketFilter:
    """Multi-stage market filter pipeline.

    Filters are applied in order:
        1. Status filter (active/open markets only)
        2. Price filter (within tradeable range)
        3. Volume filter (minimum volume threshold)
        4. Liquidity filter (minimum liquidity threshold)
        5. Custom filters (user-defined)

    Usage:
        mf = MarketFilter(min_price=0.10, max_price=0.90)
        tradeable = mf.apply(markets)
    """

    def __init__(
        self,
        min_price: float = None,
        max_price: float = None,
        min_volume: float = None,
        min_liquidity: float = None,
    ):
        self.min_price = min_price or MIN_PRICE
        self.max_price = max_price or MAX_PRICE
        self.min_volume = min_volume or MIN_VOLUME
        self.min_liquidity = min_liquidity or MIN_LIQUIDITY
        self._custom_filters = []

    def add_filter(self, filter_fn):
        """Add a custom filter function.

        filter_fn(market) -> bool: return True to keep, False to discard.
        """
        self._custom_filters.append(filter_fn)

    def apply(self, markets: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Apply all filters to a list of markets.

        Returns: filtered list of tradeable markets.
        """
        original_count = len(markets)
        result = []

        for market in markets:
            if not self._passes_all(market):
                continue
            result.append(market)

        logger.debug(
            f"Filter: {original_count} → {len(result)} markets "
            f"(price={self.min_price}-{self.max_price}, "
            f"vol≥{self.min_volume}, liq≥{self.min_liquidity})"
        )
        return result

    def _passes_all(self, market: Dict[str, Any]) -> bool:
        """Check if a market passes all filter stages."""
        # 1. Status
        if market.get("closed") or market.get("resolved"):
            return False

        # 2. Price
        price = self._get_price(market)
        if price is None or price < self.min_price or price > self.max_price:
            return False

        # 3. Volume
        volume = float(market.get("volume", 0) or 0)
        if volume < self.min_volume:
            return False

        # 4. Liquidity
        liquidity = float(market.get("liquidity", 0) or 0)
        if liquidity < self.min_liquidity:
            return False

        # 5. Custom filters
        for fn in self._custom_filters:
            try:
                if not fn(market):
                    return False
            except Exception:
                continue

        return True

    def _get_price(self, market: Dict[str, Any]):
        """Extract YES price from market data."""
        # Direct price field
        price = market.get("price")
        if price is not None:
            return float(price)

        # Polymarket outcomePrices format (JSON array string)
        outcome_prices = market.get("outcomePrices")
        if outcome_prices:
            try:
                import json
                if isinstance(outcome_prices, str):
                    prices = json.loads(outcome_prices)
                else:
                    prices = outcome_prices
                if prices:
                    return float(prices[0])
            except (json.JSONDecodeError, IndexError, TypeError):
                pass

        return None
