"""
Live Trader — Polymarket CLOB API integration.

Uses py-clob-client for real order placement.
Falls back to simulation mode if no valid wallet key.
"""

import logging
from typing import Dict, Any, Optional

from config import PRIVATE_KEY, POLYMARKET_HOST, POLYMARKET_API_KEY, POLYMARKET_SECRET, POLYMARKET_PASSPHRASE

logger = logging.getLogger("toolkit.live_trader")


class LiveTrader:
    """Live trading via the Polymarket CLOB API.

    Requires:
        - py-clob-client package
        - Valid Polygon wallet private key
        - Polymarket API credentials

    Falls back to simulation mode if credentials are missing.
    """

    def __init__(self):
        self.client = None
        self.simulation = False

        if not PRIVATE_KEY or len(PRIVATE_KEY) < 64:
            logger.warning("No valid PRIVATE_KEY — running in simulation mode")
            self.simulation = True
            return

        try:
            from py_clob_client.client import ClobClient
            from py_clob_client.clob_types import OrderArgs, ApiCreds

            creds = ApiCreds(
                api_key=POLYMARKET_API_KEY,
                api_secret=POLYMARKET_SECRET,
                api_passphrase=POLYMARKET_PASSPHRASE,
            )

            self.client = ClobClient(
                POLYMARKET_HOST,
                key=PRIVATE_KEY,
                chain_id=137,  # Polygon mainnet
                creds=creds,
            )
            logger.info("Live trader initialized — connected to Polymarket CLOB")

        except ImportError:
            logger.warning("py-clob-client not installed — simulation mode")
            self.simulation = True
        except Exception as e:
            logger.error(f"Live trader init failed: {e}")
            self.simulation = True

    def buy(self, token_id: str, price: float, size: float,
            market_name: str = "", strategy: str = "") -> Dict[str, Any]:
        """Place a buy order."""
        if self.simulation:
            logger.info(f"[SIM] BUY {market_name[:40]} | ${size:.2f} @ {price:.3f}")
            return {"status": "simulated"}

        try:
            from py_clob_client.clob_types import OrderArgs
            order = self.client.create_and_post_order(
                OrderArgs(
                    token_id=token_id,
                    price=price,
                    size=size,
                    side="BUY",
                )
            )
            logger.info(f"[LIVE] BUY {market_name[:40]} | ${size:.2f} @ {price:.3f}")
            return {"status": "filled", "order": order}

        except Exception as e:
            logger.error(f"Buy order failed: {e}")
            return {"status": "error", "error": str(e)}

    def sell(self, token_id: str, price: float, size: float,
             market_name: str = "", strategy: str = "") -> Dict[str, Any]:
        """Place a sell order."""
        if self.simulation:
            logger.info(f"[SIM] SELL {market_name[:40]} | ${size:.2f} @ {price:.3f}")
            return {"status": "simulated"}

        try:
            from py_clob_client.clob_types import OrderArgs
            order = self.client.create_and_post_order(
                OrderArgs(
                    token_id=token_id,
                    price=price,
                    size=size,
                    side="SELL",
                )
            )
            logger.info(f"[LIVE] SELL {market_name[:40]} | ${size:.2f} @ {price:.3f}")
            return {"status": "filled", "order": order}

        except Exception as e:
            logger.error(f"Sell order failed: {e}")
            return {"status": "error", "error": str(e)}

    def get_orders(self) -> list:
        """Get open orders."""
        if self.simulation or not self.client:
            return []
        try:
            return self.client.get_orders()
        except Exception:
            return []

    def cancel_all(self):
        """Cancel all open orders."""
        if self.simulation or not self.client:
            return
        try:
            self.client.cancel_all()
            logger.info("All orders cancelled")
        except Exception as e:
            logger.error(f"Cancel failed: {e}")
