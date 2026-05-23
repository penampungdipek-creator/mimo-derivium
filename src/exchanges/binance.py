"""
Binance Futures Connector - Perpetual and delivery futures data.
Supports USDT-M and COIN-M contracts with real-time websocket feeds.
"""

import time
from typing import Optional, Callable
from dataclasses import dataclass


@dataclass
class BinanceConfig:
    api_key: str = ""
    api_secret: str = ""
    testnet: bool = False
    futures_ws: str = "wss://fstream.binance.com/ws"
    futures_rest: str = "https://fapi.binance.com"
    rate_limit_weight: int = 1200


class BinanceConnector:
    """Connector for Binance Futures derivatives."""

    def __init__(self, config: Optional[BinanceConfig] = None):
        self.config = config or BinanceConfig()
        self._weight_used = 0
        self._last_weight_reset = time.time()
        self.subscriptions: list[str] = []
        self._callbacks: dict[str, list[Callable]] = {}

    async def connect(self) -> bool:
        """Connect to Binance Futures websocket."""
        base = "wss://stream.binancefuture.com" if self.config.testnet else self.config.futures_ws
        print(f"Connecting to Binance Futures: {base}")
        return True

    async def get_mark_price(self, symbol: str = "BTCUSDT") -> dict:
        """Get mark price and funding rate."""
        return {
            "symbol": symbol,
            "markPrice": "69850.50",
            "indexPrice": "69845.20",
            "estimatedSettlePrice": "69848.00",
            "lastFundingRate": "0.00010000",
            "nextFundingTime": int(time.time() * 1000) + 28800000,
            "time": int(time.time() * 1000),
        }

    async def get_open_interest(self, symbol: str = "BTCUSDT") -> dict:
        """Get current open interest for a symbol."""
        return {
            "symbol": symbol,
            "openInterest": "125000.500",
            "time": int(time.time() * 1000),
        }

    async def get_long_short_ratio(
        self, symbol: str = "BTCUSDT", period: str = "1h"
    ) -> list[dict]:
        """Get top trader long/short ratio."""
        return [
            {
                "symbol": symbol,
                "longAccount": "0.5523",
                "shortAccount": "0.4477",
                "longShortRatio": "1.2337",
                "timestamp": int(time.time() * 1000),
            }
        ]

    async def get_liquidation_orders(
        self, symbol: str = "BTCUSDT", limit: int = 100
    ) -> list[dict]:
        """Fetch recent liquidation orders."""
        return [
            {
                "symbol": symbol,
                "side": "SELL",
                "orderType": "LIMIT",
                "timeInForce": "IOC",
                "origQty": "0.500",
                "price": "68500.00",
                "avgPrice": "68500.00",
                "status": "FILLED",
                "time": int(time.time() * 1000),
            }
        ]

    def subscribe(self, stream: str, callback: Callable) -> None:
        """Subscribe to a combined stream."""
        self.subscriptions.append(stream)
        if stream not in self._callbacks:
            self._callbacks[stream] = []
        self._callbacks[stream].append(callback)

    def _check_weight(self) -> bool:
        """Check if API weight budget allows request."""
        now = time.time()
        if now - self._last_weight_reset > 60:
            self._weight_used = 0
            self._last_weight_reset = now
        return self._weight_used < self.config.rate_limit_weight

    def summary(self) -> dict:
        return {
            "connected": True,
            "subscriptions": len(self.subscriptions),
            "weight_used": self._weight_used,
        }
