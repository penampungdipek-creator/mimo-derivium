"""
OI Heatmap Generator - Tracks Open Interest concentration across strikes and expiries.
Generates heatmap data for visualization of OI clusters and gamma exposure.
"""

from dataclasses import dataclass, field
from collections import defaultdict
import math


@dataclass
class OISnapshot:
    symbol: str
    strike: float
    expiry: str
    option_type: str
    open_interest: float
    underlying_price: float
    timestamp: float


@dataclass
class GammaLevel:
    strike: float
    gamma_exposure: float
    oi_concentration: float


class OIHeatmapGenerator:
    """Generates open interest heatmap data and gamma exposure profiles."""

    def __init__(self):
        self.oi_data: dict[str, list[OISnapshot]] = defaultdict(list)
        self.gamma_levels: list[GammaLevel] = []
        self._price_history: dict[str, list[float]] = defaultdict(list)

    def update_oi(self, snapshot: OISnapshot) -> None:
        """Update OI data with a new snapshot."""
        key = f"{snapshot.symbol}_{snapshot.expiry}"
        self.oi_data[key].append(snapshot)
        self._price_history[snapshot.symbol].append(snapshot.underlying_price)

    def build_heatmap_matrix(
        self, symbol: str, expiry: str
    ) -> dict[str, list]:
        """Build strike x type OI matrix for heatmap visualization."""
        key = f"{symbol}_{expiry}"
        snapshots = self.oi_data.get(key, [])
        if not snapshots:
            return {"strikes": [], "calls_oi": [], "puts_oi": []}

        latest_by_strike: dict[float, dict] = {}
        for snap in snapshots:
            if (
                snap.strike not in latest_by_strike
                or snap.timestamp > latest_by_strike[snap.strike].get("ts", 0)
            ):
                if snap.strike not in latest_by_strike:
                    latest_by_strike[snap.strike] = {"call": 0, "put": 0, "ts": 0}
                latest_by_strike[snap.strike][snap.option_type] = snap.open_interest
                latest_by_strike[snap.strike]["ts"] = snap.timestamp

        strikes = sorted(latest_by_strike.keys())
        return {
            "strikes": strikes,
            "calls_oi": [latest_by_strike[s]["call"] for s in strikes],
            "puts_oi": [latest_by_strike[s]["put"] for s in strikes],
            "symbol": symbol,
            "expiry": expiry,
        }

    def compute_gamma_exposure(
        self, symbol: str, expiry: str, spot_price: float
    ) -> list[GammaLevel]:
        """Compute dealer gamma exposure across strikes."""
        key = f"{symbol}_{expiry}"
        snapshots = self.oi_data.get(key, [])
        levels = []

        for snap in snapshots:
            moneyness = (snap.strike - spot_price) / spot_price
            gamma = self._approximate_gamma(
                spot_price, snap.strike, 0.8, 0.05, 0.25
            )
            sign = 1.0 if snap.option_type == "call" else -1.0
            gex = sign * gamma * snap.open_interest * spot_price * 100

            levels.append(
                GammaLevel(
                    strike=snap.strike,
                    gamma_exposure=round(gex, 2),
                    oi_concentration=snap.open_interest,
                )
            )

        self.gamma_levels = sorted(levels, key=lambda x: x.strike)
        return self.gamma_levels

    def _approximate_gamma(
        self, S: float, K: float, T: float, r: float, sigma: float
    ) -> float:
        """Approximate Black-Scholes gamma using closed-form expression."""
        if T <= 0 or sigma <= 0 or S <= 0:
            return 0.0
        d1 = (math.log(S / K) + (r + 0.5 * sigma**2) * T) / (sigma * math.sqrt(T))
        phi_d1 = math.exp(-0.5 * d1**2) / math.sqrt(2 * math.pi)
        gamma = phi_d1 / (S * sigma * math.sqrt(T))
        return gamma

    def find_oi_walls(self, symbol: str, threshold_pct: float = 15.0) -> list[dict]:
        """Identify strikes with disproportionately high OI (support/resistance walls)."""
        walls = []
        for key, snapshots in self.oi_data.items():
            if not key.startswith(symbol):
                continue
            total_oi = sum(s.open_interest for s in snapshots)
            if total_oi < 1:
                continue
            for snap in snapshots:
                pct = (snap.open_interest / total_oi) * 100
                if pct >= threshold_pct:
                    walls.append(
                        {
                            "strike": snap.strike,
                            "oi": snap.open_interest,
                            "pct_of_total": round(pct, 2),
                            "type": snap.option_type,
                        }
                    )
        return sorted(walls, key=lambda x: x["pct_of_total"], reverse=True)

    def summary(self) -> dict:
        total_oi = sum(
            s.open_interest
            for snaps in self.oi_data.values()
            for s in snaps
        )
        return {
            "total_snapshots": sum(len(v) for v in self.oi_data.values()),
            "symbols_tracked": len(set(k.split("_")[0] for k in self.oi_data)),
            "total_oi": total_oi,
            "gamma_levels_computed": len(self.gamma_levels),
        }
