"""
Orderbook — fetches and analyzes CLOB orderbook data.

Provides spread calculation, imbalance ratios, liquidity depth,
and recent trade data from the Polymarket CLOB API.
"""

import logging
import requests
from typing import Dict, Any, Optional, List

from config import POLYMARKET_HOST

logger = logging.getLogger("toolkit.orderbook")


def fetch_orderbook(token_id: str, host: str = None) -> Dict[str, Any]:
    """Fetch the current orderbook for a token.

    Args:
        token_id: CLOB token ID
        host: API host (defaults to POLYMARKET_HOST)

    Returns:
        dict with bids, asks, spread, and analysis metrics
    """
    host = host or POLYMARKET_HOST

    try:
        session = requests.Session()
        resp = session.get(
            f"{host}/book",
            params={"token_id": token_id},
            timeout=5,
        )
        resp.raise_for_status()
        book = resp.json()

        bids = book.get("bids", [])
        asks = book.get("asks", [])

        return {
            "bids": bids,
            "asks": asks,
            "spread": calculate_spread(bids, asks),
            "imbalance": orderbook_imbalance(bids, asks),
            "depth": orderbook_depth(bids, asks),
            "token_id": token_id,
        }

    except Exception as e:
        logger.debug(f"Orderbook fetch failed for {token_id}: {e}")
        return {"bids": [], "asks": [], "spread": 0, "imbalance": 0, "depth": {}}


def get_recent_trades(token_id: str, host: str = None) -> List[Dict]:
    """Fetch recent trades for a token."""
    host = host or POLYMARKET_HOST

    try:
        session = requests.Session()
        resp = session.get(
            f"{host}/trades",
            params={"token_id": token_id, "limit": 20},
            timeout=5,
        )
        resp.raise_for_status()
        return resp.json() if isinstance(resp.json(), list) else []

    except Exception as e:
        logger.debug(f"Trade fetch failed for {token_id}: {e}")
        return []


def calculate_spread(bids: list, asks: list) -> float:
    """Calculate the bid-ask spread."""
    if not bids or not asks:
        return 1.0

    best_bid = float(bids[0].get("price", 0))
    best_ask = float(asks[0].get("price", 1))

    return best_ask - best_bid


def orderbook_imbalance(bids: list = None, asks: list = None,
                         orderbook: dict = None) -> float:
    """Calculate buy/sell imbalance ratio.

    Returns:
        float from -1.0 (all sell pressure) to +1.0 (all buy pressure)
    """
    if orderbook:
        bids = orderbook.get("bids", [])
        asks = orderbook.get("asks", [])

    if not bids and not asks:
        return 0.0

    bid_volume = sum(float(b.get("size", 0)) for b in (bids or []))
    ask_volume = sum(float(a.get("size", 0)) for a in (asks or []))
    total = bid_volume + ask_volume

    if total == 0:
        return 0.0

    return (bid_volume - ask_volume) / total


def orderbook_depth(bids: list, asks: list, levels: int = 5) -> Dict[str, float]:
    """Calculate orderbook depth at N levels."""
    bid_depth = sum(
        float(b.get("size", 0)) * float(b.get("price", 0))
        for b in bids[:levels]
    )
    ask_depth = sum(
        float(a.get("size", 0)) * float(a.get("price", 0))
        for a in asks[:levels]
    )

    return {
        "bid_depth": round(bid_depth, 2),
        "ask_depth": round(ask_depth, 2),
        "total_depth": round(bid_depth + ask_depth, 2),
        "ratio": round(bid_depth / ask_depth, 3) if ask_depth > 0 else 0,
    }


def liquidity_score(orderbook: Dict[str, Any]) -> float:
    """Score orderbook liquidity from 0 (illiquid) to 1 (highly liquid).

    Based on spread tightness, depth, and balance.
    """
    spread = orderbook.get("spread", 1.0)
    depth = orderbook.get("depth", {})
    total = depth.get("total_depth", 0)

    # Tighter spread = better
    spread_score = max(0, 1 - spread * 10)

    # More depth = better (normalize to ~$10K)
    depth_score = min(total / 10000, 1.0)

    return round((spread_score * 0.5 + depth_score * 0.5), 3)
