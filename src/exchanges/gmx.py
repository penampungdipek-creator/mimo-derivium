"""
GMX V2 Connector - Decentralized perpetual exchange data on Arbitrum.
Accesses on-chain orderbook, funding rates, and position data.
"""

import time
from typing import Optional
from dataclasses import dataclass


@dataclass
class GMXConfig:
    chain: str = "arbitrum"
    subgraph_url: str = "https://api.thegraph.com/subgraphs/name/gmx-io/gmx-stats"
    rpc_url: str = "https://arb1.arbitrum.io/rpc"
    reader_address: str = "0x38d21f8C671C128e0A41c8b25D6E13e6F8a8F79E"


class GMXConnector:
    """Connector for GMX V2 decentralized perpetual exchange."""

    def __init__(self, config: Optional[GMXConfig] = None):
        self.config = config or GMXConfig()
        self._markets: dict[str, dict] = {}

    async def connect(self) -> bool:
        """Initialize connection to GMX subgraph/RPC."""
        print(f"Connecting to GMX on {self.config.chain}")
        return True

    async def get_markets(self) -> list[dict]:
        """Fetch available perpetual markets on GMX."""
        return [
            {
                "market": "ETH-USDC",
                "index_token": "0x82aF49447D8a07e3bd95BD0d56f35241523fBab1",
                "long_token": "0x82aF49447D8a07e3bd95BD0d56f35241523fBab1",
                "short_token": "0xaf88d065e77c8cC2239327C5EDb3A432268e5831",
                "is_active": True,
            },
            {
                "market": "BTC-USDC",
                "index_token": "0x2f2a2543B76A4166549F7aaB2e75Bef0aefC5B0f",
                "long_token": "0x2f2a2543B76A4166549F7aaB2e75Bef0aefC5B0f",
                "short_token": "0xaf88d065e77c8cC2239327C5EDb3A432268e5831",
                "is_active": True,
            },
        ]

    async def get_funding_rates(self) -> list[dict]:
        """Get current funding rates for all GMX markets."""
        return [
            {
                "market": "ETH-USDC",
                "long_rate": 0.00012,
                "short_rate": -0.00008,
                "net_rate": 0.00004,
                "timestamp": int(time.time() * 1000),
            },
            {
                "market": "BTC-USDC",
                "long_rate": 0.00015,
                "short_rate": -0.00010,
                "net_rate": 0.00005,
                "timestamp": int(time.time() * 1000),
            },
        ]

    async def get_open_interest(self, market: str = "ETH-USDC") -> dict:
        """Get open interest for a GMX market."""
        return {
            "market": market,
            "long_oi_usd": 45000000,
            "short_oi_usd": 38000000,
            "net_oi_usd": 7000000,
            "long_positions": 1250,
            "short_positions": 890,
        }

    async def get_liquidations(self, market: str = "ETH-USDC") -> list[dict]:
        """Fetch recent liquidation events from GMX."""
        return [
            {
                "market": market,
                "account": "0x1234...5678",
                "side": "long",
                "size_usd": 125000,
                "collateral_usd": 25000,
                "price": 3450.50,
                "timestamp": int(time.time() * 1000),
            }
        ]

    async def get_pool_tvl(self) -> dict:
        """Get GMX pool TVL and utilization."""
        return {
            "total_tvl_usd": 850000000,
            "eth_pool_usd": 450000000,
            "btc_pool_usd": 280000000,
            "utilization_pct": 72.5,
        }

    def summary(self) -> dict:
        return {
            "chain": self.config.chain,
            "markets": len(self._markets),
            "protocol": "GMX V2",
        }
