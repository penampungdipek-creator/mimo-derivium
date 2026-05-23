"""
Funding Rate Arbitrage Engine - Identifies cross-exchange funding rate discrepancies.
Executes delta-neutral strategies to capture funding payments.
"""

import time
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class FundingSnapshot:
    exchange: str
    symbol: str
    funding_rate: float
    next_funding_time: float
    predicted_rate: Optional[float] = None
    timestamp: float = field(default_factory=time.time)


@dataclass
class ArbOpportunity:
    long_exchange: str
    short_exchange: str
    symbol: str
    net_rate: float
    estimated_apy: float
    confidence: float
    timestamp: float = field(default_factory=time.time)


class FundingArbitrageEngine:
    """Detects and evaluates funding rate arbitrage opportunities across exchanges."""

    def __init__(self, min_rate_bps: float = 5.0, annualization_factor: float = 1095):
        self.min_rate_bps = min_rate_bps
        self.annualization_factor = annualization_factor  # 3 funding periods/day * 365
        self.snapshots: dict[str, list[FundingSnapshot]] = {}
        self.opportunities: list[ArbOpportunity] = []

    def ingest_snapshot(self, snapshot: FundingSnapshot) -> Optional[ArbOpportunity]:
        """Ingest a funding snapshot and check for arbitrage."""
        key = snapshot.symbol
        if key not in self.snapshots:
            self.snapshots[key] = []
        self.snapshots[key].append(snapshot)

        opportunity = self._find_arb(snapshot.symbol)
        if opportunity:
            self.opportunities.append(opportunity)
        return opportunity

    def _find_arb(self, symbol: str) -> Optional[ArbOpportunity]:
        """Find best cross-exchange funding arb for a symbol."""
        snapshots = self.snapshots.get(symbol, [])
        if len(snapshots) < 2:
            return None

        latest_by_exchange: dict[str, FundingSnapshot] = {}
        for snap in snapshots:
            if (
                snap.exchange not in latest_by_exchange
                or snap.timestamp > latest_by_exchange[snap.exchange].timestamp
            ):
                latest_by_exchange[snap.exchange] = snap

        if len(latest_by_exchange) < 2:
            return None

        best_opportunity = None
        exchanges = list(latest_by_exchange.keys())

        for i in range(len(exchanges)):
            for j in range(i + 1, len(exchanges)):
                snap_a = latest_by_exchange[exchanges[i]]
                snap_b = latest_by_exchange[exchanges[j]]
                diff_bps = (snap_a.funding_rate - snap_b.funding_rate) * 10000

                if abs(diff_bps) < self.min_rate_bps:
                    continue

                if diff_bps > 0:
                    long_ex, short_ex = snap_b.exchange, snap_a.exchange
                else:
                    long_ex, short_ex = snap_a.exchange, snap_b.exchange

                net_rate = abs(snap_a.funding_rate - snap_b.funding_rate)
                apy = net_rate * self.annualization_factor * 100

                if best_opportunity is None or apy > best_opportunity.estimated_apy:
                    best_opportunity = ArbOpportunity(
                        long_exchange=long_ex,
                        short_exchange=short_ex,
                        symbol=symbol,
                        net_rate=round(net_rate, 6),
                        estimated_apy=round(apy, 2),
                        confidence=self._compute_confidence(snap_a, snap_b),
                    )

        return best_opportunity

    def _compute_confidence(
        self, snap_a: FundingSnapshot, snap_b: FundingSnapshot
    ) -> float:
        """Compute confidence score based on rate stability."""
        base = 0.5
        if snap_a.predicted_rate is not None and snap_b.predicted_rate is not None:
            pred_diff = abs(snap_a.predicted_rate - snap_b.predicted_rate)
            curr_diff = abs(snap_a.funding_rate - snap_b.funding_rate)
            if pred_diff > 0 and curr_diff > 0:
                stability = min(pred_diff / curr_diff, 1.0)
                base += stability * 0.3
        if abs(snap_a.funding_rate) < 0.01 and abs(snap_b.funding_rate) < 0.01:
            base -= 0.2
        return round(min(max(base, 0.1), 0.95), 2)

    def get_funding_heatmap_data(self, symbol: str) -> list[dict]:
        """Get funding rates across exchanges for heatmap visualization."""
        snapshots = self.snapshots.get(symbol, [])
        latest: dict[str, FundingSnapshot] = {}
        for snap in snapshots:
            if snap.exchange not in latest or snap.timestamp > latest[snap.exchange].timestamp:
                latest[snap.exchange] = snap
        return [
            {"exchange": s.exchange, "rate_bps": round(s.funding_rate * 10000, 2)}
            for s in latest.values()
        ]

    def get_opportunities(self, min_apy: float = 0.0) -> list[ArbOpportunity]:
        return [o for o in self.opportunities if o.estimated_apy >= min_apy]

    def summary(self) -> dict:
        return {
            "symbols_tracked": len(self.snapshots),
            "total_snapshots": sum(len(v) for v in self.snapshots.values()),
            "opportunities_found": len(self.opportunities),
            "best_apy": max((o.estimated_apy for o in self.opportunities), default=0),
        }
