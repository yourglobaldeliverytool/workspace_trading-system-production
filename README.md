# Trading Intelligence & Execution System

An institutional-grade, multi-asset trading intelligence and execution platform with advanced risk controls, AI ensemble layer, and production-ready architecture.

## Features

### Multi-Asset Support
- **Forex**: EUR/USD, GBP/USD, USD/JPY, and more
- **Crypto**: BTC/USD, ETH/USD, SOL/USD (NO BINANCE)
- **Metals**: XAU/USD (Gold), XAG/USD (Silver)
- **Indices**: SPX, NDX, DJI, VIX
- **Equities**: AAPL, SPY, TSLA (via Alpaca)

### Strategy Engine (26+ Strategies)

**Trend-Following:**
- EMA Crossover, SMA Crossover, Triple MA Alignment
- Supertrend, Donchian Breakout, Ichimoku Breakout
- Parabolic SAR Continuation

**Mean Reversion:**
- RSI Reversal, Stochastic Reversal
- Bollinger Reversion, Keltner Reversion
- Z-Score Reversion, VWAP Reversion

**Breakout & Momentum:**
- ATR Breakout, London/NY Range Breakout
- Volume Expansion Breakout, MACD Histogram Expansion
- Momentum Divergence Detection

**Volatility-Based:**
- ATR Compression, Bollinger Squeeze
- Volatility Regime Shift Detection
- Volatility Percentile Ranking

**Market Structure:**
- Higher-High/Lower-Low, Break of Structure (BOS)
- Liquidity Sweep Detection, Support/Resistance Clustering
- Fibonacci Confluence, Order Block Detection, Fair Value Gap

**Multi-Timeframe:**
- HTF Trend Alignment, LTF Precision Entry
- Conflict Rejection Logic, Timeframe Weight Scoring

### AI Ensemble Layer
- Weighted signal voting
- Confidence scoring with Bayesian adjustment
- Strategy agreement threshold
- Adaptive weighting by rolling performance
- Performance decay logic

### Risk Engine (Institutional Grade)
- Capital-based position sizing
- Risk per trade %
- Max portfolio exposure
- Asset correlation limiter
- Daily/Weekly loss limits
- Consecutive loss cooldown
- Volatility-adjusted SL/TP
- ATR-based dynamic SL/TP
- Risk-reward minimum enforcement
- Spread filter & Slippage tolerance
- Per-connector circuit breakers
- Global circuit breaker

### Mode Separation
- **VERIFIED_TEST**: Simulated execution, no live API calls
- **LIVE**: Real trading with safety checks

### Data Validation
- Multi-source price validation
- Outlier rejection
- Deviation threshold logic
- Fallback connectors
- Connector health scoring
- Latency threshold filter

## Installation

### Prerequisites
- Python 3.11+
- Docker (for deployment)

### Setup

1. Clone the repository:
```bash
git clone <repository-url>
cd trading-system
```

2. Create virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Configure environment:
```bash
cp .env.example .env
# Edit .env with your API keys
```

## Configuration

### Environment Variables

```bash
# Mode
MODE=VERIFIED_TEST  # or LIVE

# API Keys
ALPACA_API_KEY=your_key
ALPACA_SECRET_KEY=your_secret
POLYGON_API_KEY=your_key
TELEGRAM_BOT_TOKEN=your_token
TELEGRAM_CHAT_ID=your_chat_id

# Risk Management
CAPITAL=10000.0
RISK_PER_TRADE=0.02
```

## Usage

### Running Self-Tests

```bash
python tests/test_self_validation.py
```

### Running the System

```bash
python main.py
```

### Docker Deployment

```bash
docker build -t trading-system .
docker run -d --name trading-system trading-system
```

### Railway Deployment

```bash
railway up
```

## Architecture

```
trading-system/
├── config/           # Configuration management
├── connectors/       # Data connectors (multi-asset)
├── strategies/       # Trading strategies
├── indicators/       # Technical indicators
├── risk/            # Risk management engine
├── execution/       # Order execution
├── ensemble/        # AI ensemble layer
├── data_validation/ # Data validation
├── utils/           # Helper functions
├── logging/         # Logging & notifications
├── registry/        # Strategy registry
├── tests/           # Self-validation tests
├── main.py          # Application entry point
├── Dockerfile       # Container configuration
└── railway.toml     # Railway deployment config
```

## Safety Features

- ✅ No hardcoded API keys
- ✅ Circuit breakers per connector
- ✅ Global circuit breaker
- ✅ Graceful degradation
- ✅ No infinite retry loops
- ✅ No 401 retry storms
- ✅ No DNS retry storms
- ✅ Automatic retry with caps
- ✅ Timeout protection
- ✅ Health scoring for all connectors
- ✅ Strict mode separation
- ✅ Zero Binance references

## Monitoring

### Telegram Notifications
- Trade executions
- Trading signals
- Risk events
- System alerts
- Daily summaries

### Health Check
```bash
curl http://localhost:8080/health
```

## License

Proprietary - Institutional Use Only

## Support

For issues and questions, contact the development team.