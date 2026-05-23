"""
Orderbook Visualizer - Provides depth analysis, imbalance detection, and wall identification.
Processes raw orderbook snapshots into actionable microstructure signals.
"""

from dataclasses import dataclass
from collections import defaultdict
import math


@dataclass
class OrderbookLevel:
    price: float
    size: float
    side: str  # 'bid' or 'ask'


@dataclass
class OrderbookSnapshot:
    symbol: str
    bids: list[tuple[float, float]]  # (price, size)
    asks: list[tuple[float, float]]
    timestamp: float
    exchange: str = ""


@dataclass
class DepthImbalance:
    symbol: str
    bid_depth: float
    ask_depth: float
    imbalance_ratio: float
    pressure: str  # 'buy', 'sell', 'neutral'
    wall_price: float = 0.0
    wall_size: float = 0.0


class OrderbookVisualizer:
    """Analyzes orderbook depth and detects structural imbalances."""

    def __init__(self, wall_threshold_pct: float = 5.0, depth_levels: int = 20):
        self.wall_threshold = wall_threshold_pct
        self.depth_levels = depth_levels
        self.snapshots: list[OrderbookSnapshot] = []
        self.imbalances: list[DepthImbalance] = []

    def ingest_snapshot(self, snapshot: OrderbookSnapshot) -> DepthImbalance:
        """Ingest an orderbook snapshot and compute depth imbalance."""
        self.snapshots.append(snapshot)
        imbalance = self._compute_imbalance(snapshot)
        self.imbalances.append(imbalance)
        return imbalance

    def _compute_imbalance(self, snap: OrderbookSnapshot) -> DepthImbalance:
        """Compute bid/ask depth imbalance."""
        bid_depth = sum(size for _, size in snap.bids[: self.depth_levels])
        ask_depth = sum(size for _, size in snap.asks[: self.depth_levels])
        total = bid_depth + ask_depth

        if total < 1e-9:
            ratio = 0.0
        else:
            ratio = (bid_depth - ask_depth) / total

        if ratio > 0.2:
            pressure = "buy"
        elif ratio < -0.2:
            pressure = "sell"
        else:
            pressure = "neutral"

        wall_price, wall_size = self._find_wall(snap)

        return DepthImbalance(
            symbol=snap.symbol,
            bid_depth=round(bid_depth, 4),
            ask_depth=round(ask_depth, 4),
            imbalance_ratio=round(ratio, 4),
            pressure=pressure,
            wall_price=wall_price,
            wall_size=wall_size,
        )

    def _find_wall(self, snap: OrderbookSnapshot) -> tuple[float, float]:
        """Find the largest single order (wall) in the book."""
        all_levels = [(p, s, "bid") for p, s in snap.bids] + [
            (p, s, "ask") for p, s in snap.asks
        ]
        if not all_levels:
            return (0.0, 0.0)

        total_size = sum(s for _, s, _ in all_levels)
        threshold = total_size * (self.wall_threshold / 100)

        best = max(all_levels, key=lambda x: x[1])
        if best[1] >= threshold:
            return (best[0], best[1])
        return (0.0, 0.0)

    def compute_vwap(self, snapshot: OrderbookSnapshot, side: str = "bid") -> float:
        """Compute volume-weighted average price for a side of the book."""
        levels = snapshot.bids if side == "bid" else snapshot.asks
        total_volume = sum(s for _, s in levels[:self.depth_levels])
        if total_volume < 1e-9:
            return 0.0
        vwap = sum(p * s for p, s in levels[:self.depth_levels]) / total_volume
        return round(vwap, 6)

    def compute_spread_metrics(self, snapshot: OrderbookSnapshot) -> dict:
        """Compute bid-ask spread and related metrics."""
        if not snapshot.bids or not snapshot.asks:
            return {}
        best_bid = snapshot.bids[0][0]
        best_ask = snapshot.asks[0][0]
        spread = best_ask - best_bid
        mid_price = (best_bid + best_ask) / 2
        spread_bps = (spread / mid_price) * 10000 if mid_price > 0 else 0

        return {
            "best_bid": best_bid,
            "best_ask": best_ask,
            "spread": round(spread, 6),
            "spread_bps": round(spread_bps, 2),
            "mid_price": round(mid_price, 6),
        }

    def detect_spoofing_signals(self, window: int = 5) -> list[dict]:
        """Detect potential spoofing by tracking order appearance/disappearance."""
        signals = []
        recent = self.snapshots[-window:]
        if len(recent) < 2:
            return signals

        for i in range(1, len(recent)):
            prev_orders = {(p, s) for p, s in recent[i - 1].bids + recent[i - 1].asks}
            curr_orders = {(p, s) for p, s in recent[i].bids + recent[i].asks}
            removed = prev_orders - curr_orders
            for price, size in removed:
                if size > 10:
                    signals.append({
                        "type": "order_removed",
                        "price": price,
                        "size": size,
                        "timestamp": recent[i].timestamp,
                    })
        return signals

    def get_depth_chart_data(self, snapshot: OrderbookSnapshot) -> dict:
        """Get cumulative depth data for visualization."""
        bid_prices, bid_cum = [], []
        ask_prices, ask_cum = [], []
        cum = 0.0
        for p, s in sorted(snapshot.bids, reverse=True)[:self.depth_levels]:
            cum += s
            bid_prices.append(p)
            bid_cum.append(round(cum, 4))
        cum = 0.0
        for p, s in sorted(snapshot.asks)[:self.depth_levels]:
            cum += s
            ask_prices.append(p)
            ask_cum.append(round(cum, 4))
        return {
            "bid_prices": bid_prices,
            "bid_cumulative": bid_cum,
            "ask_prices": ask_prices,
            "ask_cumulative": ask_cum,
        }

    def summary(self) -> dict:
        return {
            "snapshots_processed": len(self.snapshots),
            "imbalances_detected": len(self.imbalances),
            "buy_pressure_count": sum(1 for i in self.imbalances if i.pressure == "buy"),
            "sell_pressure_count": sum(1 for i in self.imbalances if i.pressure == "sell"),
            "walls_detected": sum(1 for i in self.imbalances if i.wall_size > 0),
        }
