# MiMo Derivium - Methodology Documentation

## Overview

MiMo Derivium employs a multi-layered approach to derivatives market analysis, combining quantitative signals from market microstructure data with AI-powered reasoning to generate high-conviction trading theses.

## Signal Processing Pipeline

### 1. Data Ingestion Layer

Real-time data flows from multiple exchanges through websocket connections:

- **Deribit**: Primary options data (BTC/ETH options, futures)
- **Binance Futures**: Perpetual funding rates, OI, liquidations
- **OKX**: Unified derivatives with portfolio margin
- **GMX V2**: On-chain perpetual data (Arbitrum)
- **Hyperliquid**: L1 DEX orderbook and vault data

### 2. Signal Extraction Layer

Raw data is transformed into quantifiable signals:

#### Options Flow Analysis
- Monitors trade size relative to rolling baseline (EMA)
- Detects sweep orders (aggressive, urgency-driven executions)
- Tracks put/call ratio dynamics and max pain migration
- Unusual volume triggers when trade size > 3x EMA baseline

#### OI Heatmap & Gamma Exposure
- Maps OI concentration across strike/expiry dimensions
- Computes dealer gamma exposure using Black-Scholes approximation
- Identifies OI walls (strikes with >15% of total OI)
- Tracks gamma flip points (where dealer positioning flips)

#### Funding Rate Arbitrage
- Compares funding rates across exchanges for same underlying
- Identifies delta-neutral opportunities (long perp on low-rate exchange, short on high-rate)
- Computes APY using 3x daily funding (8-hour intervals)
- Confidence scoring based on predicted vs. current rate stability

#### Liquidation Prediction
- Models position leverage distribution from OI data
- Computes liquidation price levels for each leverage bucket
- Detects cascade risk when cumulative volume at a level > 5% of total OI
- Estimates price impact using square-root market impact model

#### Orderbook Microstructure
- Computes bid/ask depth imbalance ratio
- Identifies large resting orders (walls) > 5% of total book
- Tracks order appearance/disappearance for spoofing detection
- VWAP calculation for both sides of the book

### 3. Cross-Module Synthesis

The Thesis Generator combines signals using weighted scoring:

| Signal Source | Weight |
|---|---|
| Options Flow | 25% |
| OI Change | 20% |
| Funding Rate | 15% |
| Liquidation Map | 15% |
| Whale Activity | 15% |
| Basis Trade | 10% |

### 4. AI Reasoning Layer

MiMo 100T provides chain-of-thought reasoning:

1. **Observation**: Extract key data points from context
2. **Hypothesis**: Form directional hypothesis
3. **Evidence**: Gather supporting/contradicting signals
4. **Conclusion**: Draw conviction-weighted conclusion

## Mathematical Foundations

### Black-Scholes Framework
All option pricing uses the Black-Scholes model with:
- Log-normal price distribution
- Constant volatility (surface interpolation for term structure)
- Risk-free rate from US Treasury yields

### Implied Volatility Computation
Newton-Raphson method for IV extraction:
- Initial guess: 30% (σ₀ = 0.30)
- Convergence tolerance: 1e-6
- Max iterations: 100

### Market Impact Model
Liquidation cascade impact estimated via:
```
impact = sqrt(volume / total_OI) * 5.0
```
Capped at 25% to prevent unrealistic estimates.

## Risk Management

- All signals include confidence scores (0-1)
- Multiple contradicting signals reduce thesis confidence
- Liquidation cascade severity classified as: low/medium/high/critical
- Basis trade risk scored on: basis magnitude, time to expiry, annualized yield

## Data Quality

- Stale data detection (>5 min = stale for perp data)
- Cross-validation between exchanges for price consistency
- Outlier detection using statistical bounds
- Rate limiting per exchange to prevent API bans

---

*Last updated: May 2026*
*MiMo Research Team*
