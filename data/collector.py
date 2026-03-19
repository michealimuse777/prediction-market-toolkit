"""
Market Collector — fetches market data from the Polymarket Gamma API.

Provides a clean interface for retrieving active markets,
parsing response fields, and extracting token IDs.
"""

import json
import logging
import requests
from typing import List, Dict, Any, Optional

from config import GAMMA_API

logger = logging.getLogger("toolkit.collector")


class MarketCollector:
    """Fetches and normalizes market data from the Polymarket API.

    Usage:
        collector = MarketCollector()
        markets = collector.get_markets(limit=50)
        for m in markets:
            print(f"{m['question']} — ${m['price']:.3f}")
    """

    def __init__(self, base_url: str = None):
        self.base_url = base_url or GAMMA_API
        self._session = requests.Session()
        self._session.headers.update({"User-Agent": "PredictionMarketToolkit/1.0"})

    def get_markets(self, limit: int = 50, **kwargs) -> List[Dict[str, Any]]:
        """Fetch active, unresolved markets sorted by liquidity.

        Args:
            limit: Maximum number of markets to return
            **kwargs: Additional query parameters

        Returns:
            List of normalized market dicts with keys:
                id, question, price, volume, liquidity, category,
                clob_token_ids, end_date, ...
        """
        try:
            params = {
                "limit": limit,
                "active": "true",
                "closed": "false",
                "order": "liquidityNum",
                "ascending": "false",
                **kwargs,
            }
            resp = self._session.get(
                f"{self.base_url}/markets",
                params=params,
                timeout=10,
            )
            resp.raise_for_status()
            raw_markets = resp.json()

            markets = []
            for m in raw_markets:
                normalized = self._normalize(m)
                if normalized:
                    markets.append(normalized)

            logger.info(f"Fetched {len(markets)} markets from Gamma API")
            return markets

        except requests.RequestException as e:
            logger.error(f"Market fetch failed: {e}")
            return []

    def get_market(self, market_id: str) -> Optional[Dict[str, Any]]:
        """Fetch a single market by ID."""
        try:
            resp = self._session.get(
                f"{self.base_url}/markets/{market_id}",
                timeout=10,
            )
            resp.raise_for_status()
            return self._normalize(resp.json())
        except Exception as e:
            logger.error(f"Failed to fetch market {market_id}: {e}")
            return None

    def _normalize(self, raw: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Normalize a raw Gamma API market response.

        Handles JSON-string fields like outcomePrices and clobTokenIds.
        """
        try:
            # Parse JSON string fields
            outcome_prices = raw.get("outcomePrices", "[]")
            if isinstance(outcome_prices, str):
                try:
                    outcome_prices = json.loads(outcome_prices)
                except json.JSONDecodeError:
                    outcome_prices = []

            clob_ids = raw.get("clobTokenIds", "[]")
            if isinstance(clob_ids, str):
                try:
                    clob_ids = json.loads(clob_ids)
                except json.JSONDecodeError:
                    clob_ids = []

            # Extract YES price
            price = 0.0
            if outcome_prices:
                price = float(outcome_prices[0])
            elif raw.get("lastTradePrice"):
                price = float(raw["lastTradePrice"])

            return {
                "id": raw.get("id", ""),
                "question": raw.get("question", ""),
                "price": price,
                "volume": float(raw.get("volume", 0) or 0),
                "liquidity": float(raw.get("liquidity", 0) or 0),
                "category": raw.get("category", ""),
                "clob_token_ids": clob_ids,
                "end_date": raw.get("endDate") or raw.get("end_date_iso"),
                "outcome_prices": outcome_prices,
                "closed": raw.get("closed", False),
                "resolved": raw.get("resolved", False),
                "raw": raw,
            }
        except Exception as e:
            logger.debug(f"Failed to normalize market: {e}")
            return None
