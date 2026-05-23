"""
Liquidation Predictor - Estimates liquidation price levels and cascade risk.
Uses open interest distribution and leverage profiles to predict squeeze events.
"""

import math
from dataclasses import dataclass, field
from collections import defaultdict


@dataclass
class LiquidationLevel:
    price: float
    volume_at_risk: float
    side: str  # 'long' or 'short'
    leverage_bucket: str
    cumulative_volume: float = 0.0


@dataclass
class CascadeRisk:
    trigger_price: float
    direction: str
    cascade_volume: float
    cascade_depth: int
    severity: str  # 'low', 'medium', 'high', 'critical'
    estimated_price_impact_pct: float


class LiquidationPredictor:
    """Predicts liquidation events and cascade risk from OI/leverage distribution."""

    def __init__(self, cascade_threshold: float = 0.05):
        self.cascade_threshold = cascade_threshold
        self.positions: dict[str, list[dict]] = defaultdict(list)
        self.liq_levels: list[LiquidationLevel] = []
        self.cascade_risks: list[CascadeRisk] = []

    def add_position(
        self,
        symbol: str,
        entry_price: float,
        leverage: float,
        size: float,
        side: str,
        margin_type: str = "cross",
    ) -> None:
        """Add a position to the model."""
        if side == "long":
            liq_price = entry_price * (1 - 1 / leverage * 0.9)
        else:
            liq_price = entry_price * (1 + 1 / leverage * 0.9)

        bucket = f"{int(leverage)}x"
        self.positions[symbol].append(
            {
                "entry_price": entry_price,
                "leverage": leverage,
                "size": size,
                "side": side,
                "liq_price": round(liq_price, 2),
                "margin_type": margin_type,
                "bucket": bucket,
            }
        )

    def compute_liquidation_map(self, symbol: str) -> list[LiquidationLevel]:
        """Compute aggregated liquidation levels for a symbol."""
        positions = self.positions.get(symbol, [])
        levels = defaultdict(lambda: {"long_vol": 0.0, "short_vol": 0.0, "buckets": set()})

        for pos in positions:
            price_key = round(pos["liq_price"], 0)
            if pos["side"] == "long":
                levels[price_key]["long_vol"] += pos["size"]
            else:
                levels[price_key]["short_vol"] += pos["size"]
            levels[price_key]["buckets"].add(pos["bucket"])

        result = []
        long_cumulative = 0.0
        short_cumulative = 0.0

        for price in sorted(levels.keys()):
            data = levels[price]
            long_cumulative += data["long_vol"]
            short_cumulative += data["short_vol"]

            if data["long_vol"] > 0:
                result.append(
                    LiquidationLevel(
                        price=price,
                        volume_at_risk=data["long_vol"],
                        side="long",
                        leverage_bucket=",".join(data["buckets"]),
                        cumulative_volume=long_cumulative,
                    )
                )
            if data["short_vol"] > 0:
                result.append(
                    LiquidationLevel(
                        price=price,
                        volume_at_risk=data["short_vol"],
                        side="short",
                        leverage_bucket=",".join(data["buckets"]),
                        cumulative_volume=short_cumulative,
                    )
                )

        self.liq_levels = sorted(result, key=lambda x: x.price)
        return self.liq_levels

    def detect_cascade_risk(
        self, symbol: str, current_price: float, total_oi: float
    ) -> list[CascadeRisk]:
        """Detect potential liquidation cascade events."""
        self.compute_liquidation_map(symbol)
        risks = []
        cascade_buffer = []

        for level in self.liq_levels:
            distance_pct = abs(level.price - current_price) / current_price
            if distance_pct > 0.15:
                continue

            volume_ratio = level.volume_at_risk / max(total_oi, 1)
            cascade_buffer.append(level)

            if volume_ratio >= self.cascade_threshold:
                depth = len(cascade_buffer)
                severity = self._classify_severity(volume_ratio, depth)
                impact = self._estimate_impact(
                    level.volume_at_risk, total_oi, current_price
                )

                risks.append(
                    CascadeRisk(
                        trigger_price=level.price,
                        direction="down" if level.side == "long" else "up",
                        cascade_volume=level.cumulative_volume,
                        cascade_depth=depth,
                        severity=severity,
                        estimated_price_impact_pct=round(impact, 2),
                    )
                )

        self.cascade_risks = risks
        return risks

    def _classify_severity(self, volume_ratio: float, depth: int) -> str:
        if volume_ratio > 0.2 or depth > 10:
            return "critical"
        elif volume_ratio > 0.1 or depth > 5:
            return "high"
        elif volume_ratio > 0.05 or depth > 3:
            return "medium"
        return "low"

    def _estimate_impact(
        self, volume: float, total_oi: float, price: float
    ) -> float:
        """Estimate price impact of liquidation cascade."""
        if total_oi < 1:
            return 0.0
        ratio = volume / total_oi
        impact = math.sqrt(ratio) * 5.0
        return min(impact, 25.0)

    def get_liquidation_heatmap(self, symbol: str) -> list[dict]:
        """Get data formatted for liquidation heatmap visualization."""
        return [
            {
                "price": lvl.price,
                "volume": lvl.volume_at_risk,
                "side": lvl.side,
                "cumulative": lvl.cumulative_volume,
            }
            for lvl in self.liq_levels
        ]

    def summary(self) -> dict:
        return {
            "positions_tracked": sum(len(v) for v in self.positions.values()),
            "symbols": list(self.positions.keys()),
            "liquidation_levels": len(self.liq_levels),
            "cascade_risks": len(self.cascade_risks),
            "critical_risks": sum(1 for r in self.cascade_risks if r.severity == "critical"),
        }
