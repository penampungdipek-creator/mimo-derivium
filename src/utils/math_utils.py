"""
Math Utilities - Statistical and financial math functions for derivatives analytics.
"""

import math
from typing import Optional


class MathUtils:
    """Collection of mathematical utilities for derivatives pricing and analysis."""

    @staticmethod
    def black_scholes_call(S: float, K: float, T: float, r: float, sigma: float) -> float:
        """Black-Scholes call option price."""
        if T <= 0 or sigma <= 0:
            return max(S - K, 0)
        d1 = (math.log(S / K) + (r + 0.5 * sigma**2) * T) / (sigma * math.sqrt(T))
        d2 = d1 - sigma * math.sqrt(T)
        return S * MathUtils._norm_cdf(d1) - K * math.exp(-r * T) * MathUtils._norm_cdf(d2)

    @staticmethod
    def black_scholes_put(S: float, K: float, T: float, r: float, sigma: float) -> float:
        """Black-Scholes put option price."""
        if T <= 0 or sigma <= 0:
            return max(K - S, 0)
        call = MathUtils.black_scholes_call(S, K, T, r, sigma)
        return call - S + K * math.exp(-r * T)

    @staticmethod
    def implied_vol(
        market_price: float, S: float, K: float, T: float, r: float,
        option_type: str = "call", tol: float = 1e-6, max_iter: int = 100
    ) -> Optional[float]:
        """Compute implied volatility using Newton-Raphson method."""
        sigma = 0.3
        for _ in range(max_iter):
            if option_type == "call":
                price = MathUtils.black_scholes_call(S, K, T, r, sigma)
            else:
                price = MathUtils.black_scholes_put(S, K, T, r, sigma)
            vega = MathUtils._vega(S, K, T, r, sigma)
            if abs(vega) < 1e-10:
                return None
            diff = price - market_price
            if abs(diff) < tol:
                return round(sigma, 6)
            sigma -= diff / vega
            sigma = max(sigma, 0.001)
        return round(sigma, 6) if sigma > 0 else None

    @staticmethod
    def delta(S: float, K: float, T: float, r: float, sigma: float, option_type: str = "call") -> float:
        """Compute option delta."""
        if T <= 0 or sigma <= 0:
            return 1.0 if S > K and option_type == "call" else -1.0 if S < K and option_type == "put" else 0.0
        d1 = (math.log(S / K) + (r + 0.5 * sigma**2) * T) / (sigma * math.sqrt(T))
        if option_type == "call":
            return MathUtils._norm_cdf(d1)
        return MathUtils._norm_cdf(d1) - 1

    @staticmethod
    def gamma(S: float, K: float, T: float, r: float, sigma: float) -> float:
        """Compute option gamma."""
        if T <= 0 or sigma <= 0 or S <= 0:
            return 0.0
        d1 = (math.log(S / K) + (r + 0.5 * sigma**2) * T) / (sigma * math.sqrt(T))
        return MathUtils._norm_pdf(d1) / (S * sigma * math.sqrt(T))

    @staticmethod
    def vega(S: float, K: float, T: float, r: float, sigma: float) -> float:
        """Compute option vega."""
        return MathUtils._vega(S, K, T, r, sigma)

    @staticmethod
    def _vega(S: float, K: float, T: float, r: float, sigma: float) -> float:
        if T <= 0 or sigma <= 0 or S <= 0:
            return 0.0
        d1 = (math.log(S / K) + (r + 0.5 * sigma**2) * T) / (sigma * math.sqrt(T))
        return S * MathUtils._norm_pdf(d1) * math.sqrt(T)

    @staticmethod
    def ewma(data: list[float], span: int) -> list[float]:
        """Compute exponentially weighted moving average."""
        if not data:
            return []
        alpha = 2.0 / (span + 1)
        result = [data[0]]
        for i in range(1, len(data)):
            result.append(alpha * data[i] + (1 - alpha) * result[-1])
        return result

    @staticmethod
    def realized_vol(prices: list[float], window: int = 20) -> list[float]:
        """Compute rolling realized volatility from price series."""
        if len(prices) < 2:
            return []
        returns = [
            math.log(prices[i] / prices[i - 1])
            for i in range(1, len(prices))
        ]
        vols = []
        for i in range(len(returns)):
            start = max(0, i - window + 1)
            window_returns = returns[start:i + 1]
            if len(window_returns) < 2:
                vols.append(0.0)
                continue
            mean = sum(window_returns) / len(window_returns)
            var = sum((r - mean) ** 2 for r in window_returns) / (len(window_returns) - 1)
            vols.append(round(math.sqrt(var) * math.sqrt(365), 6))
        return vols

    @staticmethod
    def sharpe_ratio(returns: list[float], risk_free_rate: float = 0.05) -> float:
        """Compute annualized Sharpe ratio."""
        if len(returns) < 2:
            return 0.0
        mean = sum(returns) / len(returns)
        var = sum((r - mean) ** 2 for r in returns) / (len(returns) - 1)
        std = math.sqrt(var)
        if std < 1e-10:
            return 0.0
        daily_rf = risk_free_rate / 365
        return round((mean - daily_rf) / std * math.sqrt(365), 4)

    @staticmethod
    def _norm_cdf(x: float) -> float:
        return 0.5 * (1 + math.erf(x / math.sqrt(2)))

    @staticmethod
    def _norm_pdf(x: float) -> float:
        return math.exp(-0.5 * x * x) / math.sqrt(2 * math.pi)
