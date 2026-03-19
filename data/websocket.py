"""
WebSocket Engine — persistent, auto-reconnecting market stream.

Connects to the Polymarket CLOB WebSocket for real-time
orderbook updates and trade events.
"""

import asyncio
import json
import logging
from typing import Callable, Set, List, Optional

logger = logging.getLogger("toolkit.websocket")

DEFAULT_WS_URL = "wss://ws-subscriptions-clob.polymarket.com/ws/market"


class MarketStream:
    """Persistent WebSocket connection to Polymarket CLOB stream.

    Features:
        - Auto-reconnection with exponential backoff
        - Batch subscription by token ID
        - Callback-driven message handling
        - Graceful shutdown

    Usage:
        async def on_message(data):
            print(f"Got: {data}")

        stream = MarketStream(on_message)
        stream.set_tokens(["token_abc", "token_def"])
        await stream.connect()
    """

    def __init__(self, message_handler: Callable, ws_url: str = None):
        self.message_handler = message_handler
        self.ws_url = ws_url or DEFAULT_WS_URL
        self.connected = False
        self.ws = None
        self._subscribed_tokens: Set[str] = set()

    def set_tokens(self, token_ids: List[str]):
        """Update the list of tokens to subscribe to.

        Called by the trading engine after fetching markets so
        the stream always tracks the most active assets.
        """
        self._subscribed_tokens = set(str(t) for t in token_ids if t)

    async def connect(self):
        """Start the infinite reconnection loop.

        Automatically reconnects on disconnection with backoff.
        """
        try:
            import websockets
        except ImportError:
            logger.error("websockets package not installed. Run: pip install websockets")
            return

        backoff = 3
        while True:
            try:
                logger.info(f"Connecting to WebSocket: {self.ws_url}")
                async with websockets.connect(
                    self.ws_url,
                    ping_interval=20,
                    ping_timeout=20,
                    open_timeout=30,
                    close_timeout=10,
                    max_size=2**22,  # 4 MB max message
                ) as ws:
                    self.ws = ws
                    self.connected = True
                    backoff = 3  # Reset on success
                    logger.info("WebSocket connected")

                    # Subscribe to active tokens
                    await self._subscribe(ws)

                    # Read loop
                    while True:
                        raw = await ws.recv()
                        try:
                            data = json.loads(raw)
                            await self.message_handler(data)
                        except json.JSONDecodeError:
                            continue

            except asyncio.CancelledError:
                logger.info("WebSocket client shut down")
                break
            except Exception as e:
                self.connected = False
                if "shutdown" in str(e).lower() or "closed" in str(e).lower():
                    break
                logger.warning(f"WebSocket error: {e} — reconnecting in {backoff}s")
                try:
                    await asyncio.sleep(backoff)
                except asyncio.CancelledError:
                    break
                backoff = min(backoff * 2, 60)

    async def _subscribe(self, ws):
        """Send subscription messages for tracked tokens.

        Polymarket uses the format:
            {"assets_ids": ["<token_1>", ...], "type": "market"}
        """
        tokens = list(self._subscribed_tokens)
        if not tokens:
            logger.warning("No tokens to subscribe to")
            return

        # Send in chunks of 100 (API limit)
        chunk_size = 100
        for i in range(0, len(tokens), chunk_size):
            chunk = tokens[i : i + chunk_size]
            msg = {"assets_ids": chunk, "type": "market"}
            await ws.send(json.dumps(msg))

        logger.info(
            f"Subscribed to {len(tokens)} tokens "
            f"({(len(tokens) - 1) // chunk_size + 1} batches)"
        )

    async def resubscribe(self, token_ids: List[str]):
        """Live-update subscriptions without reconnecting."""
        self.set_tokens(token_ids)
        if self.ws and self.connected:
            await self._subscribe(self.ws)

    async def disconnect(self):
        """Gracefully close the connection."""
        if self.ws:
            await self.ws.close()
            self.connected = False
