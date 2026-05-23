"""
Options Flow Analyzer - Detects unusual options activity and institutional positioning.
Monitors block trades, sweep orders, and put/call skew anomalies.
"""

import time
from dataclasses import dataclass, field
from typing import Optional
from collections import defaultdict


@dataclass
class OptionsTrade:
    symbol: str
    strike: float
    expiry: str
    option_type: str  # 'call' or 'put'
    size: float
    price: float
    timestamp: float
    is_sweep: bool = False
    exchange: str = "deribit"


@dataclass
class FlowSignal:
    signal_type: str
    symbol: str
    direction: str
    confidence: float
    details: dict = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)


class OptionsFlowAnalyzer:
    """Analyzes options order flow for unusual activity patterns."""

    def __init__(self, volume_threshold_multiplier: float = 3.0):
        self.volume_threshold = volume_threshold_multiplier
        self.trade_history: list[OptionsTrade] = []
        self.signals: list[FlowSignal] = []
        self.volume_baseline: dict[str, float] = defaultdict(float)
        self._pcr_window: list[tuple[float, float]] = []  # (timestamp, put_vol / call_vol)

    def ingest_trade(self, trade: OptionsTrade) -> Optional[FlowSignal]:
        """Ingest a single options trade and check for anomalies."""
        self.trade_history.append(trade)
        key = f"{trade.symbol}_{trade.option_type}"
        self._update_baseline(key, trade.size)
        signal = None

        if self._is_unusual_volume(key, trade.size):
            signal = FlowSignal(
                signal_type="unusual_volume",
                symbol=trade.symbol,
                direction="bullish" if trade.option_type == "call" else "bearish",
                confidence=min(trade.size / (self.volume_baseline[key] + 1e-9), 1.0),
                details={
                    "trade_size": trade.size,
                    "baseline": self.volume_baseline[key],
                    "strike": trade.strike,
                    "expiry": trade.expiry,
                },
            )
        elif trade.is_sweep:
            signal = FlowSignal(
                signal_type="sweep_detected",
                symbol=trade.symbol,
                direction="bullish" if trade.option_type == "call" else "bearish",
                confidence=0.75,
                details={"strike": trade.strike, "size": trade.size},
            )

        if signal:
            self.signals.append(signal)
        return signal

    def _update_baseline(self, key: str, size: float) -> None:
        """Exponential moving average update for volume baseline."""
        alpha = 0.05
        self.volume_baseline[key] = (
            alpha * size + (1 - alpha) * self.volume_baseline[key]
        )

    def _is_unusual_volume(self, key: str, size: float) -> bool:
        baseline = self.volume_baseline[key]
        if baseline < 1.0:
            return False
        return size > baseline * self.volume_threshold

    def compute_put_call_ratio(self, window_seconds: float = 3600.0) -> float:
        """Compute put/call volume ratio over a time window."""
        now = time.time()
        cutoff = now - window_seconds
        put_vol = sum(
            t.size for t in self.trade_history
            if t.option_type == "put" and t.timestamp >= cutoff
        )
        call_vol = sum(
            t.size for t in self.trade_history
            if t.option_type == "call" and t.timestamp >= cutoff
        )
        if call_vol < 1e-9:
            return float("inf") if put_vol > 0 else 0.0
        ratio = put_vol / call_vol
        self._pcr_window.append((now, ratio))
        return ratio

    def detect_max_pain_shift(self, symbol: str) -> Optional[dict]:
        """Detect if max pain strike is shifting significantly."""
        strikes = defaultdict(float)
        for t in self.trade_history:
            if t.symbol == symbol:
                strikes[t.strike] += t.size * t.price

        if len(strikes) < 3:
            return None

        total_premium = sum(strikes.values())
        weighted_strike = sum(k * v for k, v in strikes.items()) / total_premium
        sorted_strikes = sorted(strikes.keys())
        mid = len(sorted_strikes) // 2
        return {
            "symbol": symbol,
            "weighted_strike": round(weighted_strike, 2),
            "max_pain_estimate": sorted_strikes[mid],
            "total_premium": round(total_premium, 2),
        }

    def get_recent_signals(self, n: int = 10) -> list[FlowSignal]:
        return self.signals[-n:]

    def summary(self) -> dict:
        return {
            "total_trades": len(self.trade_history),
            "total_signals": len(self.signals),
            "baseline_symbols": len(self.volume_baseline),
            "recent_pcr": self._pcr_window[-1][1] if self._pcr_window else None,
        }
