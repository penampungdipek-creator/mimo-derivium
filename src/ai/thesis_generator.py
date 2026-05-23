"""
Thesis Generator - Generates market theses from derivatives signals.
Synthesizes options flow, OI, funding, and liquidation data into narratives.
"""

import time
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class MarketSignal:
    signal_type: str
    source: str
    direction: str
    strength: float
    data: dict = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)


@dataclass
class Thesis:
    title: str
    narrative: str
    direction: str
    confidence: float
    time_horizon: str
    supporting_signals: list[MarketSignal]
    risk_factors: list[str]
    price_targets: dict = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)


class ThesisGenerator:
    """Generates trading theses by synthesizing multiple signal sources."""

    def __init__(self):
        self.signals: list[MarketSignal] = []
        self.theses: list[Thesis] = []
        self.signal_weights = {
            "options_flow": 0.25,
            "oi_change": 0.20,
            "funding_rate": 0.15,
            "liquidation_map": 0.15,
            "whale_activity": 0.15,
            "basis_trade": 0.10,
        }

    def ingest_signal(self, signal: MarketSignal) -> None:
        """Add a market signal to the synthesis engine."""
        self.signals.append(signal)

    def generate_thesis(self, symbol: str, time_horizon: str = "24h") -> Optional[Thesis]:
        """Generate a market thesis from accumulated signals."""
        relevant = [
            s for s in self.signals[-50:]
            if s.data.get("symbol") == symbol or symbol in str(s.data)
        ]
        if len(relevant) < 2:
            return None

        direction_score = self._compute_direction_score(relevant)
        confidence = self._compute_confidence(relevant)
        direction = "bullish" if direction_score > 0.1 else "bearish" if direction_score < -0.1 else "neutral"

        if direction == "neutral":
            return None

        narrative = self._build_narrative(relevant, direction, symbol)
        risk_factors = self._identify_risks(relevant, direction)
        targets = self._compute_targets(relevant, direction)

        thesis = Thesis(
            title=f"{symbol} {direction.upper()} Thesis ({time_horizon})",
            narrative=narrative,
            direction=direction,
            confidence=round(confidence, 2),
            time_horizon=time_horizon,
            supporting_signals=relevant,
            risk_factors=risk_factors,
            price_targets=targets,
        )
        self.theses.append(thesis)
        return thesis

    def _compute_direction_score(self, signals: list[MarketSignal]) -> float:
        """Compute weighted directional score from signals."""
        total_weight = 0
        weighted_score = 0

        for sig in signals:
            weight = self.signal_weights.get(sig.signal_type, 0.1)
            direction_val = 1.0 if sig.direction == "bullish" else -1.0 if sig.direction == "bearish" else 0
            weighted_score += direction_val * sig.strength * weight
            total_weight += weight

        return weighted_score / max(total_weight, 0.01)

    def _compute_confidence(self, signals: list[MarketSignal]) -> float:
        """Compute confidence score based on signal agreement."""
        directions = [s.direction for s in signals]
        bullish = directions.count("bullish")
        bearish = directions.count("bearish")
        total = len(directions)
        if total == 0:
            return 0.0
        agreement = max(bullish, bearish) / total
        avg_strength = sum(s.strength for s in signals) / total
        return agreement * avg_strength

    def _build_narrative(
        self, signals: list[MarketSignal], direction: str, symbol: str
    ) -> str:
        """Build human-readable narrative from signals."""
        signal_summary = {}
        for s in signals:
            if s.signal_type not in signal_summary:
                signal_summary[s.signal_type] = []
            signal_summary[s.signal_type].append(s)

        parts = [f"Thesis: {symbol} shows {direction} momentum."]
        if "options_flow" in signal_summary:
            n = len(signal_summary["options_flow"])
            parts.append(f"Options flow shows {n} significant signals.")
        if "funding_rate" in signal_summary:
            parts.append("Funding rates support the directional bias.")
        if "whale_activity" in signal_summary:
            parts.append("Whale positioning aligns with thesis.")
        if "liquidation_map" in signal_summary:
            parts.append("Liquidation clusters create potential for cascade moves.")
        return " ".join(parts)

    def _identify_risks(self, signals: list[MarketSignal], direction: str) -> list[str]:
        """Identify risk factors that could invalidate the thesis."""
        risks = []
        contra = sum(1 for s in signals if s.direction != direction and s.direction != "neutral")
        if contra > len(signals) * 0.3:
            risks.append(f"{contra} contradicting signals detected")
        if any(s.strength < 0.3 for s in signals):
            risks.append("Some signals have low confidence")
        risks.append("Macro event risk - monitor news flow")
        return risks

    def _compute_targets(self, signals: list[MarketSignal], direction: str) -> dict:
        """Compute price targets from signal data."""
        prices = [s.data.get("current_price", 0) for s in signals if "current_price" in s.data]
        if not prices:
            return {}
        current = sum(prices) / len(prices)
        mult = 1 if direction == "bullish" else -1
        return {
            "current": round(current, 2),
            "target_1": round(current * (1 + mult * 0.03), 2),
            "target_2": round(current * (1 + mult * 0.07), 2),
            "stop_loss": round(current * (1 - mult * 0.02), 2),
        }

    def get_active_theses(self) -> list[Thesis]:
        return [t for t in self.theses if t.confidence > 0.5]

    def summary(self) -> dict:
        return {
            "signals_processed": len(self.signals),
            "theses_generated": len(self.theses),
            "high_confidence": sum(1 for t in self.theses if t.confidence > 0.7),
        }
