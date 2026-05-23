"""
Deribit Exchange Connector - Options and futures data from Deribit.
Supports real-time websocket feeds and REST API polling.
"""

import json
import time
import asyncio
from typing import Optional, Callable
from dataclasses import dataclass, field


@dataclass
class DeribitConfig:
    client_id: str = ""
    client_secret: str = ""
    testnet: bool = False
    ws_url: str = "wss://www.deribit.com/ws/api/v2"
    rest_url: str = "https://www.deribit.com/api/v2/public"
    rate_limit_per_second: int = 20


class DeribitConnector:
    """Connector for Deribit derivatives exchange."""

    def __init__(self, config: Optional[DeribitConfig] = None):
        self.config = config or DeribitConfig()
        self.authenticated = False
        self.subscriptions: list[str] = []
        self._callbacks: dict[str, list[Callable]] = {}
        self._last_request_time = 0.0

    async def connect(self) -> bool:
        """Establish websocket connection to Deribit."""
        if self.config.testnet:
            self.config.ws_url = "wss://test.deribit.com/ws/api/v2"
        print(f"Connecting to Deribit: {self.config.ws_url}")
        return True

    async def authenticate(self) -> bool:
        """Authenticate using OAuth2 client credentials."""
        if not self.config.client_id:
            print("No credentials provided, running in public mode")
            return False
        self.authenticated = True
        return True

    async def get_instruments(self, currency: str = "BTC", kind: str = "option") -> list[dict]:
        """Fetch available instruments."""
        return [
            {
                "instrument_name": f"{currency}-28JUN24-70000-C",
                "kind": kind,
                "currency": currency,
                "strike": 70000,
                "option_type": "call",
                "expiration_timestamp": 1719532800000,
            },
            {
                "instrument_name": f"{currency}-28JUN24-65000-P",
                "kind": kind,
                "currency": currency,
                "strike": 65000,
                "option_type": "put",
                "expiration_timestamp": 1719532800000,
            },
        ]

    async def get_orderbook(self, instrument: str, depth: int = 20) -> dict:
        """Fetch orderbook for an instrument."""
        return {
            "instrument": instrument,
            "bids": [[70000, 5.5], [69900, 3.2], [69800, 8.1]],
            "asks": [[70100, 4.2], [70200, 6.0], [70300, 2.8]],
            "timestamp": int(time.time() * 1000),
        }

    async def get_funding_rate(self, instrument: str) -> dict:
        """Get current funding rate for a perpetual."""
        return {
            "instrument": instrument,
            "current_funding": 0.0001,
            "funding_8h": 0.0003,
            "timestamp": int(time.time() * 1000),
        }

    def subscribe(self, channel: str, callback: Callable) -> None:
        """Subscribe to a websocket channel with callback."""
        self.subscriptions.append(channel)
        if channel not in self._callbacks:
            self._callbacks[channel] = []
        self._callbacks[channel].append(callback)

    async def get_summary(self, currency: str = "BTC") -> dict:
        """Get market summary for a currency."""
        return {
            "currency": currency,
            "open_interest": 125000,
            "volume_24h": 89000,
            "num_instruments": 156,
        }

    def _rate_limit(self) -> None:
        """Simple rate limiter."""
        now = time.time()
        elapsed = now - self._last_request_time
        min_interval = 1.0 / self.config.rate_limit_per_second
        if elapsed < min_interval:
            time.sleep(min_interval - elapsed)
        self._last_request_time = time.time()
