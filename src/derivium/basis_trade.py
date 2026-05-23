"""
Basis Trade Analyzer - Identifies cash-and-carry and reverse cash-and-carry opportunities.
Analyzes spot-futures basis, term structure, and roll yield.
"""

import math
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class BasisQuote:
    exchange: str
    symbol: str
    spot_price: float
    futures_price: float
    days_to_expiry: float
    timestamp: float = field(default_factory=0.0)


@dataclass
class BasisTrade:
    exchange: str
    symbol: str
    direction: str  # 'cash_carry' or 'reverse_cash_carry'
    basis_pct: float
    annualized_yield: float
    spot_entry: float
    futures_entry: float
    days_to_expiry: float
    risk_score: float


class BasisTradeAnalyzer:
    """Identifies and evaluates basis trading opportunities in crypto derivatives."""

    def __init__(self, min_annual_yield: float = 5.0):
        self.min_annual_yield = min_annual_yield
        self.quotes: dict[str, list[BasisQuote]] = {}
        self.trades: list[BasisTrade] = []
        self.term_structure: dict[str, list[dict]] = {}

    def ingest_quote(self, quote: BasisQuote) -> Optional[BasisTrade]:
        """Ingest a basis quote and check for trade opportunities."""
        key = f"{quote.exchange}_{quote.symbol}"
        if key not in self.quotes:
            self.quotes[key] = []
        self.quotes[key].append(quote)

        self._update_term_structure(quote)
        trade = self._evaluate_trade(quote)
        if trade:
            self.trades.append(trade)
        return trade

    def _evaluate_trade(self, quote: BasisQuote) -> Optional[BasisTrade]:
        """Evaluate whether a basis trade is viable."""
        if quote.spot_price <= 0 or quote.days_to_expiry <= 0:
            return None

        basis_pct = ((quote.futures_price - quote.spot_price) / quote.spot_price) * 100
        annualized = basis_pct * (365 / quote.days_to_expiry)

        if abs(annualized) < self.min_annual_yield:
            return None

        if quote.futures_price > quote.spot_price:
            direction = "cash_carry"
        else:
            direction = "reverse_cash_carry"

        risk_score = self._compute_risk(basis_pct, quote.days_to_expiry, annualized)

        return BasisTrade(
            exchange=quote.exchange,
            symbol=quote.symbol,
            direction=direction,
            basis_pct=round(basis_pct, 4),
            annualized_yield=round(annualized, 2),
            spot_entry=quote.spot_price,
            futures_entry=quote.futures_price,
            days_to_expiry=quote.days_to_expiry,
            risk_score=round(risk_score, 2),
        )

    def _compute_risk(self, basis_pct: float, dte: float, annualized: float) -> float:
        """Compute risk score (0-1) for the basis trade."""
        risk = 0.0
        if abs(basis_pct) > 10:
            risk += 0.3
        if dte < 7:
            risk += 0.2
        if abs(annualized) > 50:
            risk += 0.2
        if dte > 180:
            risk += 0.1
        return min(risk, 1.0)

    def _update_term_structure(self, quote: BasisQuote) -> None:
        """Update term structure data for a symbol."""
        key = f"{quote.exchange}_{quote.symbol}"
        if key not in self.term_structure:
            self.term_structure[key] = []
        basis_pct = ((quote.futures_price - quote.spot_price) / quote.spot_price) * 100
        self.term_structure[key].append({
            "dte": quote.days_to_expiry,
            "basis_pct": round(basis_pct, 4),
            "timestamp": quote.timestamp,
        })

    def get_term_structure(self, exchange: str, symbol: str) -> list[dict]:
        """Get the futures term structure curve data."""
        key = f"{exchange}_{symbol}"
        entries = self.term_structure.get(key, [])
        seen_dte = {}
        for e in entries:
            seen_dte[e["dte"]] = e
        return sorted(seen_dte.values(), key=lambda x: x["dte"])

    def compute_implied_repo_rate(self, quote: BasisQuote) -> Optional[float]:
        """Compute implied repo rate from the basis."""
        if quote.days_to_expiry <= 0 or quote.spot_price <= 0:
            return None
        basis = quote.futures_price - quote.spot_price
        repo = (basis / quote.spot_price) * (365 / quote.days_to_expiry) * 100
        return round(repo, 4)

    def compute_roll_yield(self, near_quote: BasisQuote, far_quote: BasisQuote) -> dict:
        """Compute roll yield between two contract months."""
        near_basis = (near_quote.futures_price - near_quote.spot_price) / near_quote.spot_price
        far_basis = (far_quote.futures_price - far_quote.spot_price) / far_quote.spot_price
        dte_diff = abs(far_quote.days_to_expiry - near_quote.days_to_expiry)
        if dte_diff < 1:
            dte_diff = 1
        roll_yield = (far_basis - near_basis) * (365 / dte_diff) * 100
        return {
            "near_basis_pct": round(near_basis * 100, 4),
            "far_basis_pct": round(far_basis * 100, 4),
            "roll_yield_annualized": round(roll_yield, 2),
            "contango": far_basis > near_basis,
        }

    def get_opportunities(self) -> list[BasisTrade]:
        return sorted(self.trades, key=lambda t: abs(t.annualized_yield), reverse=True)

    def summary(self) -> dict:
        return {
            "quotes_ingested": sum(len(v) for v in self.quotes.values()),
            "symbols_tracked": len(self.quotes),
            "trades_found": len(self.trades),
            "best_yield": max(
                (abs(t.annualized_yield) for t in self.trades), default=0
            ),
            "term_structures": len(self.term_structure),
        }
