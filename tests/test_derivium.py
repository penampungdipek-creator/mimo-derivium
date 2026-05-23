"""
MiMo Derivium Test Suite - Unit tests for core analytics modules.
"""

import pytest
import time
import math
from src.derivium.options_flow import OptionsFlowAnalyzer, OptionsTrade
from src.derivium.oi_heatmap import OIHeatmapGenerator, OISnapshot
from src.derivium.funding_arb import FundingArbitrageEngine, FundingSnapshot
from src.derivium.liquidation_predictor import LiquidationPredictor
from src.derivium.orderbook_viz import OrderbookVisualizer, OrderbookSnapshot
from src.derivium.perp_aggregator import PerpAggregator, PerpTick
from src.derivium.basis_trade import BasisTradeAnalyzer, BasisQuote
from src.derivium.vol_surface import VolSurfaceBuilder, VolPoint
from src.derivium.whale_tracker import WhaleTracker, WhaleMovement
from src.utils.math_utils import MathUtils


class TestOptionsFlow:
    def test_trade_ingestion(self):
        analyzer = OptionsFlowAnalyzer()
        trade = OptionsTrade("BTC", 70000, "2024-06-28", "call", 100, 0.05, time.time())
        analyzer.ingest_trade(trade)
        assert len(analyzer.trade_history) == 1

    def test_unusual_volume_detection(self):
        analyzer = OptionsFlowAnalyzer(volume_threshold_multiplier=2.0)
        for i in range(10):
            t = OptionsTrade("BTC", 70000, "2024-06-28", "call", 10, 0.05, time.time())
            analyzer.ingest_trade(t)
        big_trade = OptionsTrade("BTC", 70000, "2024-06-28", "call", 100, 0.05, time.time())
        signal = analyzer.ingest_trade(big_trade)
        assert signal is not None

    def test_put_call_ratio(self):
        analyzer = OptionsFlowAnalyzer()
        for i in range(5):
            analyzer.ingest_trade(OptionsTrade("BTC", 70000, "2024-06-28", "put", 100, 0.05, time.time()))
        for i in range(5):
            analyzer.ingest_trade(OptionsTrade("BTC", 70000, "2024-06-28", "call", 100, 0.05, time.time()))
        pcr = analyzer.compute_put_call_ratio()
        assert pcr == 1.0


class TestOIHeatmap:
    def test_heatmap_matrix(self):
        gen = OIHeatmapGenerator()
        for strike in [65000, 67000, 70000, 73000]:
            gen.update_oi(OISnapshot("BTC", strike, "2024-06-28", "call", 1000, 70000, time.time()))
            gen.update_oi(OISnapshot("BTC", strike, "2024-06-28", "put", 800, 70000, time.time()))
        matrix = gen.build_heatmap_matrix("BTC", "2024-06-28")
        assert len(matrix["strikes"]) == 4

    def test_gamma_exposure(self):
        gen = OIHeatmapGenerator()
        gen.update_oi(OISnapshot("BTC", 70000, "2024-06-28", "call", 5000, 69500, time.time()))
        levels = gen.compute_gamma_exposure("BTC", "2024-06-28", 69500)
        assert len(levels) > 0


class TestFundingArb:
    def test_arbitrage_detection(self):
        engine = FundingArbitrageEngine(min_rate_bps=1.0)
        engine.ingest_snapshot(FundingSnapshot("binance", "BTC", 0.001, time.time() + 28800))
        engine.ingest_snapshot(FundingSnapshot("okx", "BTC", 0.0001, time.time() + 28800))
        assert len(engine.opportunities) > 0

    def test_funding_heatmap(self):
        engine = FundingArbitrageEngine()
        engine.ingest_snapshot(FundingSnapshot("binance", "BTC", 0.001, time.time()))
        engine.ingest_snapshot(FundingSnapshot("okx", "BTC", 0.002, time.time()))
        data = engine.get_funding_heatmap_data("BTC")
        assert len(data) == 2


class TestLiquidationPredictor:
    def test_liquidation_map(self):
        pred = LiquidationPredictor()
        pred.add_position("BTC", 70000, 10, 1.0, "long")
        pred.add_position("BTC", 68000, 20, 0.5, "long")
        pred.add_position("BTC", 72000, 15, 0.8, "short")
        levels = pred.compute_liquidation_map("BTC")
        assert len(levels) > 0

    def test_cascade_detection(self):
        pred = LiquidationPredictor()
        for i in range(20):
            pred.add_position("BTC", 70000, 10, 1.0, "long")
        risks = pred.detect_cascade_risk("BTC", 69500, 100)
        assert isinstance(risks, list)


class TestOrderbookViz:
    def test_depth_imbalance(self):
        viz = OrderbookVisualizer()
        snap = OrderbookSnapshot(
            "BTC",
            [(69800, 10), (69700, 20), (69600, 15)],
            [(69900, 5), (70000, 8), (70100, 3)],
            time.time(),
        )
        imbalance = viz.ingest_snapshot(snap)
        assert imbalance.pressure == "buy"

    def test_spread_metrics(self):
        viz = OrderbookVisualizer()
        snap = OrderbookSnapshot("BTC", [(69800, 10)], [(69810, 10)], time.time())
        metrics = viz.compute_spread_metrics(snap)
        assert metrics["spread"] == 10


class TestBasisTrade:
    def test_basis_opportunity(self):
        analyzer = BasisTradeAnalyzer(min_annual_yield=1.0)
        quote = BasisQuote("binance", "BTC", 69000, 70000, 30)
        trade = analyzer.ingest_quote(quote)
        assert trade is not None
        assert trade.direction == "cash_carry"


class TestVolSurface:
    def test_skew_computation(self):
        builder = VolSurfaceBuilder()
        for strike in range(60000, 80000, 2000):
            iv = 0.5 + 0.00001 * abs(strike - 70000)
            builder.add_point("BTC", VolPoint(strike, 30, iv, "call", delta=0.5))
        surface = builder.build_surface("BTC")
        assert surface is not None


class TestWhaleTracker:
    def test_alert_generation(self):
        tracker = WhaleTracker(min_usd_value=10000)
        m = WhaleMovement("0xabc", "BTC", 10, "deposit", "exchange", usd_value=2000000)
        alert = tracker.ingest_movement(m)
        assert alert is not None

    def test_accumulation_detection(self):
        tracker = WhaleTracker(min_usd_value=10000)
        for _ in range(5):
            tracker.ingest_movement(WhaleMovement("0xabc", "BTC", 10, "inflow", "whale", usd_value=500000))
        leaders = tracker.get_accumulation_leaders()
        assert len(leaders) > 0


class TestMathUtils:
    def test_black_scholes(self):
        call = MathUtils.black_scholes_call(100, 100, 1, 0.05, 0.2)
        assert call > 0
        put = MathUtils.black_scholes_put(100, 100, 1, 0.05, 0.2)
        assert put > 0

    def test_implied_vol(self):
        price = MathUtils.black_scholes_call(100, 100, 1, 0.05, 0.3)
        iv = MathUtils.implied_vol(price, 100, 100, 1, 0.05)
        assert iv is not None
        assert abs(iv - 0.3) < 0.01

    def test_ewma(self):
        data = [1.0, 2.0, 3.0, 4.0, 5.0]
        result = MathUtils.ewma(data, 3)
        assert len(result) == 5

    def test_realized_vol(self):
        prices = [100 + i * 0.5 for i in range(30)]
        vols = MathUtils.realized_vol(prices, 10)
        assert len(vols) > 0

    def test_sharpe_ratio(self):
        returns = [0.01, -0.005, 0.02, -0.01, 0.015]
        sr = MathUtils.sharpe_ratio(returns)
        assert isinstance(sr, float)
