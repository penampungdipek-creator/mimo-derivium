"""
Perpetual Futures Aggregator - Aggregates perpetual contract data across exchanges.
Provides unified view of funding, OI, volume, and basis for perp markets.
"""

import time
from dataclasses import dataclass, field
from collections import defaultdict
from typing import Optional


@dataclass
class PerpTick:
    exchange: str
    symbol: str
    mark_price: float
    index_price: float
    funding_rate: float
    next_funding_time: float
    open_interest: float
    volume_24h: float
    timestamp: float = field(default_factory=time.time)


@dataclass
class AggregatedPerp:
    symbol: str
    exchanges: list[str]
    avg_mark_price: float
    avg_funding_rate: float
    total_oi: float
    total_volume_24h: float
    max_basis_bps: float
    mark_dispersion: float
    timestamp: float = field(default_factory=time.time)


class PerpAggregator:
    """Aggregates perpetual futures data across multiple exchanges."""

    def __init__(self):
        self.ticks: dict[str, dict[str, PerpTick]] = defaultdict(dict)
        self.aggregated: dict[str, AggregatedPerp] = {}
        self.history: dict[str, list[AggregatedPerp]] = defaultdict(list)

    def ingest_tick(self, tick: PerpTick) -> Optional[AggregatedPerp]:
        """Ingest a perp tick and recompute aggregation."""
        self.ticks[tick.symbol][tick.exchange] = tick
        return self._aggregate(tick.symbol)

    def _aggregate(self, symbol: str) -> AggregatedPerp:
        """Compute aggregated metrics across exchanges for a symbol."""
        ticks = list(self.ticks[symbol].values())
        if not ticks:
            return None

        exchanges = [t.exchange for t in ticks]
        mark_prices = [t.mark_price for t in ticks]
        funding_rates = [t.funding_rate for t in ticks]

        avg_mark = sum(mark_prices) / len(mark_prices)
        avg_funding = sum(funding_rates) / len(funding_rates)
        total_oi = sum(t.open_interest for t in ticks)
        total_vol = sum(t.volume_24h for t in ticks)

        max_basis = 0.0
        if avg_mark > 0:
            for t in ticks:
                basis = abs(t.mark_price - t.index_price) / t.index_price * 10000
                max_basis = max(max_basis, basis)

        dispersion = 0.0
        if len(mark_prices) > 1:
            mean = avg_mark
            variance = sum((p - mean) ** 2 for p in mark_prices) / len(mark_prices)
            dispersion = variance ** 0.5

        agg = AggregatedPerp(
            symbol=symbol,
            exchanges=exchanges,
            avg_mark_price=round(avg_mark, 6),
            avg_funding_rate=round(avg_funding, 8),
            total_oi=round(total_oi, 2),
            total_volume_24h=round(total_vol, 2),
            max_basis_bps=round(max_basis, 2),
            mark_dispersion=round(dispersion, 6),
        )

        self.aggregated[symbol] = agg
        self.history[symbol].append(agg)
        return agg

    def get_cross_exchange_basis(self, symbol: str) -> list[dict]:
        """Get basis (mark-index) comparison across exchanges."""
        ticks = self.ticks.get(symbol, {})
        result = []
        for ex, tick in ticks.items():
            basis = (tick.mark_price - tick.index_price) / tick.index_price * 10000
            result.append({
                "exchange": ex,
                "mark_price": tick.mark_price,
                "index_price": tick.index_price,
                "basis_bps": round(basis, 2),
            })
        return sorted(result, key=lambda x: x["basis_bps"], reverse=True)

    def get_funding_comparison(self, symbol: str) -> list[dict]:
        """Compare funding rates across exchanges."""
        ticks = self.ticks.get(symbol, {})
        return [
            {
                "exchange": ex,
                "funding_rate_pct": round(tick.funding_rate * 100, 4),
                "annualized_pct": round(tick.funding_rate * 1095 * 100, 2),
            }
            for ex, tick in ticks.items()
        ]

    def detect_volume_anomaly(self, symbol: str, threshold: float = 3.0) -> Optional[dict]:
        """Detect unusual volume spikes across exchanges."""
        history = self.history.get(symbol, [])
        if len(history) < 10:
            return None
        recent_vols = [h.total_volume_24h for h in history[-10:]]
        avg_vol = sum(recent_vols) / len(recent_vols)
        current = recent_vols[-1]
        if avg_vol > 0 and current > avg_vol * threshold:
            return {
                "symbol": symbol,
                "current_volume": current,
                "average_volume": round(avg_vol, 2),
                "multiple": round(current / avg_vol, 2),
            }
        return None

    def get_all_symbols(self) -> list[str]:
        return list(self.ticks.keys())

    def summary(self) -> dict:
        return {
            "symbols_aggregated": len(self.aggregated),
            "total_exchanges": len(set(
                ex for ticks in self.ticks.values() for ex in ticks
            )),
            "total_oi": round(sum(a.total_oi for a in self.aggregated.values()), 2),
            "total_volume_24h": round(
                sum(a.total_volume_24h for a in self.aggregated.values()), 2
            ),
        }
