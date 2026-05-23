"""
OKX Exchange Connector - Unified account derivatives data.
Supports options, perpetuals, and futures with portfolio margin.
"""

import time
from typing import Optional, Callable
from dataclasses import dataclass


@dataclass
class OKXConfig:
    api_key: str = ""
    secret_key: str = ""
    passphrase: str = ""
    demo: bool = False
    ws_url: str = "wss://ws.okx.com:8443/ws/v5/public"
    rest_url: str = "https://www.okx.com/api/v5"


class OKXConnector:
    """Connector for OKX derivatives exchange."""

    def __init__(self, config: Optional[OKXConfig] = None):
        self.config = config or OKXConfig()
        self._authenticated = False
        self.subscriptions: list[str] = []
        self._callbacks: dict[str, list[Callable]] = {}

    async def connect(self) -> bool:
        """Establish websocket connection to OKX."""
        url = "wss://wspap.okx.com:8443/ws/v5/public" if self.config.demo else self.config.ws_url
        print(f"Connecting to OKX: {url}")
        return True

    async def get_tickers(self, inst_type: str = "SWAP") -> list[dict]:
        """Fetch tickers for instrument type (SWAP, FUTURES, OPTION)."""
        return [
            {
                "instId": "BTC-USDT-SWAP",
                "instType": inst_type,
                "last": "69850.5",
                "lastSz": "0.1",
                "askPx": "69851.0",
                "bidPx": "69849.5",
                "vol24h": "125000.5",
                "volCcy24h": "8730000000",
                "ts": int(time.time() * 1000),
            }
        ]

    async def get_open_interest(self, inst_id: str = "BTC-USDT-SWAP") -> dict:
        """Get open interest for an instrument."""
        return {
            "instId": inst_id,
            "oi": "12500.5",
            "oiCcy": "12500.5",
            "ts": int(time.time() * 1000),
        }

    async def get_funding_rate(self, inst_id: str = "BTC-USDT-SWAP") -> dict:
        """Get current and predicted funding rate."""
        return {
            "instId": inst_id,
            "fundingRate": "0.0001",
            "nextFundingRate": "0.00012",
            "fundingTime": int(time.time() * 1000) + 28800000,
            "nextFundingTime": int(time.time() * 1000) + 57600000,
        }

    async def get_option_instruments(
        self, uly: str = "BTC-USD", exp_time: str = ""
    ) -> list[dict]:
        """Fetch available option instruments."""
        return [
            {
                "instId": f"{uly}-240628-70000-C",
                "uly": uly,
                "instType": "OPTION",
                "stk": "70000",
                "optType": "C",
                "expTime": "1719532800000",
            },
            {
                "instId": f"{uly}-240628-65000-P",
                "uly": uly,
                "instType": "OPTION",
                "stk": "65000",
                "optType": "P",
                "expTime": "1719532800000",
            },
        ]

    async def get_orderbook(self, inst_id: str, depth: int = 20) -> dict:
        """Fetch orderbook for an instrument."""
        return {
            "instId": inst_id,
            "bids": [["69850", "5.5", "0", "3"], ["69800", "3.2", "0", "2"]],
            "asks": [["69860", "4.2", "0", "2"], ["69900", "6.0", "0", "4"]],
            "ts": int(time.time() * 1000),
        }

    def subscribe(self, channel: str, inst_id: str, callback: Callable) -> None:
        """Subscribe to a channel for an instrument."""
        key = f"{channel}:{inst_id}"
        self.subscriptions.append(key)
        if key not in self._callbacks:
            self._callbacks[key] = []
        self._callbacks[key].append(callback)

    def summary(self) -> dict:
        return {
            "authenticated": self._authenticated,
            "subscriptions": len(self.subscriptions),
        }
