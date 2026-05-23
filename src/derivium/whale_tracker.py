"""
Whale Tracker - Monitors large wallet movements and positions on-chain and via derivatives.
Detects accumulation, distribution, and hedging patterns of large holders.
"""

import time
from dataclasses import dataclass, field
from collections import defaultdict
from typing import Optional


@dataclass
class WhaleMovement:
    address: str
    symbol: str
    amount: float
    direction: str  # 'inflow', 'outflow', 'deposit', 'withdrawal'
    source: str  # 'exchange', 'defi', 'whale_wallet'
    tx_hash: str = ""
    timestamp: float = field(default_factory=time.time)
    usd_value: float = 0.0


@dataclass
class WhaleProfile:
    address: str
    total_volume: float
    net_flow: float
    activity_score: float
    last_active: float
    tags: list[str] = field(default_factory=list)
    position_bias: str = "neutral"


class WhaleTracker:
    """Tracks whale wallet activity and large holder behavior patterns."""

    def __init__(self, min_usd_value: float = 100000):
        self.min_usd = min_usd_value
        self.movements: list[WhaleMovement] = []
        self.profiles: dict[str, WhaleProfile] = {}
        self.alerts: list[dict] = []

    def ingest_movement(self, movement: WhaleMovement) -> Optional[dict]:
        """Ingest a whale movement and check for alert conditions."""
        if movement.usd_value < self.min_usd:
            return None

        self.movements.append(movement)
        self._update_profile(movement)
        alert = self._check_alerts(movement)
        if alert:
            self.alerts.append(alert)
        return alert

    def _update_profile(self, m: WhaleMovement) -> None:
        """Update whale profile with new movement."""
        if m.address not in self.profiles:
            self.profiles[m.address] = WhaleProfile(
                address=m.address,
                total_volume=0,
                net_flow=0,
                activity_score=0,
                last_active=m.timestamp,
            )
        profile = self.profiles[m.address]
        profile.total_volume += m.usd_value
        if m.direction in ("inflow", "deposit"):
            profile.net_flow += m.usd_value
        else:
            profile.net_flow -= m.usd_value
        profile.last_active = m.timestamp
        profile.activity_score = self._compute_activity_score(m.address)
        profile.position_bias = self._determine_bias(profile)

    def _compute_activity_score(self, address: str) -> float:
        """Compute activity score (0-100) based on recent activity."""
        recent = [
            m for m in self.movements
            if m.address == address and time.time() - m.timestamp < 86400
        ]
        if not recent:
            return 0.0
        score = min(len(recent) * 10, 50)
        total_val = sum(m.usd_value for m in recent)
        if total_val > 1000000:
            score += 30
        elif total_val > 500000:
            score += 20
        elif total_val > 100000:
            score += 10
        return min(score, 100)

    def _determine_bias(self, profile: WhaleProfile) -> str:
        if profile.net_flow > profile.total_volume * 0.3:
            return "accumulating"
        elif profile.net_flow < -profile.total_volume * 0.3:
            return "distributing"
        return "neutral"

    def _check_alerts(self, m: WhaleMovement) -> Optional[dict]:
        """Check if movement triggers any alert conditions."""
        if m.usd_value > 1000000:
            return {
                "type": "mega_transfer",
                "address": m.address[:10] + "...",
                "amount_usd": m.usd_value,
                "direction": m.direction,
                "timestamp": m.timestamp,
            }
        if m.direction in ("deposit", "inflow") and m.source == "exchange":
            return {
                "type": "exchange_deposit",
                "address": m.address[:10] + "...",
                "amount_usd": m.usd_value,
                "symbol": m.symbol,
                "timestamp": m.timestamp,
            }
        return None

    def get_accumulation_leaders(self, top_n: int = 10) -> list[dict]:
        """Get top accumulating whales."""
        accumulators = [
            {
                "address": p.address[:10] + "...",
                "net_flow": p.net_flow,
                "total_volume": p.total_volume,
                "bias": p.position_bias,
                "activity_score": p.activity_score,
            }
            for p in self.profiles.values()
            if p.position_bias == "accumulating"
        ]
        return sorted(accumulators, key=lambda x: x["net_flow"], reverse=True)[:top_n]

    def get_exchange_flow_summary(self, hours: float = 24) -> dict:
        """Summarize exchange inflows vs outflows."""
        cutoff = time.time() - hours * 3600
        inflows = sum(
            m.usd_value for m in self.movements
            if m.direction in ("deposit", "inflow") and m.timestamp >= cutoff
        )
        outflows = sum(
            m.usd_value for m in self.movements
            if m.direction in ("withdrawal", "outflow") and m.timestamp >= cutoff
        )
        return {
            "inflows_usd": round(inflows, 2),
            "outflows_usd": round(outflows, 2),
            "net_flow": round(outflows - inflows, 2),
            "bias": "bullish" if outflows > inflows else "bearish",
        }

    def get_whale_concentration(self) -> dict:
        """Analyze whale concentration of recent activity."""
        if not self.movements:
            return {}
        addr_volumes = defaultdict(float)
        for m in self.movements[-100:]:
            addr_volumes[m.address] += m.usd_value
        total = sum(addr_volumes.values())
        sorted_addrs = sorted(addr_volumes.items(), key=lambda x: x[1], reverse=True)
        top5_vol = sum(v for _, v in sorted_addrs[:5])
        return {
            "top5_concentration_pct": round(top5_vol / total * 100, 2) if total > 0 else 0,
            "unique_whales": len(addr_volumes),
            "total_volume": round(total, 2),
        }

    def summary(self) -> dict:
        return {
            "total_movements": len(self.movements),
            "unique_whales": len(self.profiles),
            "alerts_triggered": len(self.alerts),
            "accumulators": sum(
                1 for p in self.profiles.values() if p.position_bias == "accumulating"
            ),
            "distributors": sum(
                1 for p in self.profiles.values() if p.position_bias == "distributing"
            ),
        }
