"""
Volatility Surface Builder - Constructs implied volatility surfaces from options data.
Interpolates across strikes and tenors for complete vol landscape.
"""

import math
from dataclasses import dataclass
from collections import defaultdict
from typing import Optional


@dataclass
class VolPoint:
    strike: float
    expiry_days: float
    implied_vol: float
    option_type: str
    bid_iv: float = 0.0
    ask_iv: float = 0.0
    delta: float = 0.0
    volume: float = 0.0


class VolSurfaceBuilder:
    """Builds and interpolates implied volatility surfaces."""

    def __init__(self):
        self.vol_points: dict[str, list[VolPoint]] = defaultdict(list)
        self.surface_cache: dict[str, dict] = {}

    def add_point(self, symbol: str, point: VolPoint) -> None:
        """Add an IV data point to the surface."""
        self.vol_points[symbol].append(point)
        if symbol in self.surface_cache:
            del self.surface_cache[symbol]

    def build_surface(self, symbol: str) -> Optional[dict]:
        """Build the vol surface grid for a symbol."""
        points = self.vol_points.get(symbol, [])
        if len(points) < 4:
            return None

        strikes = sorted(set(p.strike for p in points))
        expiries = sorted(set(p.expiry_days for p in points))

        grid = {}
        for p in points:
            key = (p.strike, p.expiry_days)
            if key not in grid or p.volume > grid[key].get("volume", 0):
                grid[key] = {
                    "iv": p.implied_vol,
                    "bid_iv": p.bid_iv,
                    "ask_iv": p.ask_iv,
                    "delta": p.delta,
                    "volume": p.volume,
                }

        self.surface_cache[symbol] = {
            "strikes": strikes,
            "expiries": expiries,
            "grid": grid,
            "num_points": len(points),
        }
        return self.surface_cache[symbol]

    def interpolate_iv(
        self, symbol: str, strike: float, expiry_days: float
    ) -> Optional[float]:
        """Bilinear interpolation for IV at arbitrary strike/expiry."""
        surface = self.surface_cache.get(symbol) or self.build_surface(symbol)
        if not surface:
            return None

        strikes = surface["strikes"]
        expiries = surface["expiries"]
        grid = surface["grid"]

        if strike < strikes[0] or strike > strikes[-1]:
            return None
        if expiry_days < expiries[0] or expiry_days > expiries[-1]:
            return None

        k_idx = self._find_bracket(strikes, strike)
        t_idx = self._find_bracket(expiries, expiry_days)

        k0, k1 = strikes[k_idx], strikes[k_idx + 1]
        t0, t1 = expiries[t_idx], expiries[t_idx + 1]

        iv00 = grid.get((k0, t0), {}).get("iv", 0)
        iv01 = grid.get((k0, t1), {}).get("iv", 0)
        iv10 = grid.get((k1, t0), {}).get("iv", 0)
        iv11 = grid.get((k1, t1), {}).get("iv", 0)

        if not all([iv00, iv01, iv10, iv11]):
            return None

        dk = (strike - k0) / (k1 - k0) if k1 != k0 else 0
        dt = (expiry_days - t0) / (t1 - t0) if t1 != t0 else 0

        iv = (
            iv00 * (1 - dk) * (1 - dt)
            + iv10 * dk * (1 - dt)
            + iv01 * (1 - dk) * dt
            + iv11 * dk * dt
        )
        return round(iv, 6)

    def _find_bracket(self, values: list, target: float) -> int:
        for i in range(len(values) - 1):
            if values[i] <= target <= values[i + 1]:
                return i
        return max(0, len(values) - 2)

    def compute_vol_smile(self, symbol: str, expiry_days: float) -> list[dict]:
        """Extract vol smile for a specific expiry across strikes."""
        points = self.vol_points.get(symbol, [])
        expiry_points = [
            p for p in points if abs(p.expiry_days - expiry_days) < 1.0
        ]
        if not expiry_points:
            return []
        smile = []
        for p in sorted(expiry_points, key=lambda x: x.strike):
            smile.append({
                "strike": p.strike,
                "iv": p.implied_vol,
                "delta": p.delta,
                "type": p.option_type,
            })
        return smile

    def compute_skew(self, symbol: str, expiry_days: float) -> Optional[dict]:
        """Compute volatility skew metrics for a given expiry."""
        smile = self.compute_vol_smile(symbol, expiry_days)
        if len(smile) < 5:
            return None

        atm_point = min(smile, key=lambda x: abs(x["delta"] - 0.5))
        otm_puts = [p for p in smile if p["type"] == "put" and p["delta"] < -0.1]
        otm_calls = [p for p in smile if p["type"] == "call" and p["delta"] > 0.6]

        put_iv = otm_puts[0]["iv"] if otm_puts else atm_point["iv"]
        call_iv = otm_calls[-1]["iv"] if otm_calls else atm_point["iv"]

        return {
            "atm_iv": atm_point["iv"],
            "put_skew": round((put_iv - atm_point["iv"]) * 100, 2),
            "call_skew": round((call_iv - atm_point["iv"]) * 100, 2),
            "put_call_spread": round((put_iv - call_iv) * 100, 2),
            "skew_direction": "put" if put_iv > call_iv else "call",
        }

    def detect_vol_regime(self, symbol: str) -> str:
        """Detect current volatility regime."""
        points = self.vol_points.get(symbol, [])
        if len(points) < 10:
            return "unknown"
        avg_iv = sum(p.implied_vol for p in points) / len(points)
        if avg_iv > 1.0:
            return "extreme"
        elif avg_iv > 0.6:
            return "elevated"
        elif avg_iv > 0.3:
            return "normal"
        return "subdued"

    def summary(self) -> dict:
        return {
            "symbols": list(self.vol_points.keys()),
            "total_points": sum(len(v) for v in self.vol_points.values()),
            "cached_surfaces": len(self.surface_cache),
        }
