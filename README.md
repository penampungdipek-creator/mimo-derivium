# MiMo Derivium - Derivatives & Market Microstructure Engine

> **Powered by MiMo 100T reasoning model from Nous Research**

MiMo Derivium is a comprehensive derivatives analytics engine that monitors, analyzes, and generates trading signals from cryptocurrency derivatives markets. It combines real-time market microstructure analysis with AI-powered reasoning to identify high-conviction opportunities.

## Features

### Core Analytics
- **Options Flow Analysis** - Detects unusual options activity, sweep orders, and institutional positioning
- **OI Heatmap Generator** - Maps open interest concentration across strikes and expiries with gamma exposure
- **Funding Rate Arbitrage** - Identifies cross-exchange funding rate discrepancies for delta-neutral strategies
- **Liquidation Predictor** - Estimates liquidation levels and cascade risk from leverage distributions
- **Orderbook Visualization** - Depth analysis, imbalance detection, and wall identification
- **Perpetual Aggregator** - Unified perp market view across exchanges
- **Basis Trade Analyzer** - Cash-and-carry and reverse basis opportunities
- **Volatility Surface** - IV surface construction, interpolation, and skew analysis
- **Whale Tracker** - Monitors large wallet movements and accumulation patterns

### AI-Powered Reasoning
- **Thesis Generator** - Synthesizes multi-signal data into actionable market theses
- **MiMo Reasoning Engine** - Chain-of-thought analysis powered by MiMo 100T

### Exchange Integrations
- **Deribit** - Options leader (BTC/ETH options and futures)
- **Binance Futures** - USDT-M and COIN-M perpetuals
- **OKX** - Unified account derivatives
- **GMX V2** - Decentralized perpetuals on Arbitrum
- **Hyperliquid** - High-performance L1 DEX

## Architecture

```
mimo-derivium/
├── src/
│   ├── derivium/          # Core analytics modules
│   ├── exchanges/         # Exchange connectors
│   ├── ai/               # MiMo-powered reasoning
│   └── utils/            # Shared utilities
├── tests/                # Test suite
├── examples/             # Configuration examples
├── docs/                 # Documentation
└── assets/               # Generated assets
```

## Quick Start

### Installation

```bash
pip install -r requirements.txt
pip install -e .
```

### Configuration

```bash
cp .env.example .env
# Edit .env with your API keys
```

### Docker

```bash
docker-compose up -d
```

### Usage

```python
from derivium import OptionsFlowAnalyzer, FundingArbitrageEngine
from derivium.options_flow import OptionsTrade
from derivium.funding_arb import FundingSnapshot

# Initialize analyzers
flow = OptionsFlowAnalyzer()
funding = FundingArbitrageEngine()

# Ingest options flow
trade = OptionsTrade(
    symbol="BTC", strike=70000, expiry="2024-06-28",
    option_type="call", size=500, price=0.05,
    timestamp=time.time(), is_sweep=True
)
signal = flow.ingest_trade(trade)

# Monitor funding arbitrage
snapshot = FundingSnapshot(
    exchange="binance", symbol="BTC",
    funding_rate=0.001, next_funding_time=time.time() + 28800
)
opportunity = funding.ingest_snapshot(snapshot)
```

### AI Thesis Generation

```python
from ai import ThesisGenerator, ReasoningEngine

thesis_gen = ThesisGenerator()
reasoning = ReasoningEngine()

# Generate market thesis
thesis = thesis_gen.generate_thesis("BTC", time_horizon="24h")
print(thesis.narrative)
print(f"Confidence: {thesis.confidence}")
```

## Methodology

See [docs/methodology.md](docs/methodology.md) for detailed methodology documentation.

## Testing

```bash
make test
```

## License

MIT License - See LICENSE file for details.

## Built With

- **MiMo 100T** - Nous Research reasoning model
- **Python 3.11+** - Core runtime
- **asyncio** - Async I/O for exchange connections

---

*Maintained by MiMo Research Team*
