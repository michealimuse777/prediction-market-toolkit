<div align="center">

# 🔮 Prediction Market Toolkit

**Real-time trading infrastructure for prediction markets**

A modular, production-grade framework for building automated trading systems on [Polymarket](https://polymarket.com) and other prediction market platforms.

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://python.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

</div>

---

## ⚡ What It Does

- **Real-time market ingestion** via WebSocket and REST APIs
- **Pluggable strategy framework** — write strategies, not boilerplate
- **Signal aggregation** with configurable weights and consensus
- **Paper & live execution** through the Polymarket CLOB API
- **Risk management** with Kelly Criterion sizing and drawdown protection
- **Backtesting engine** for strategy evaluation on historical data
- **Telegram control** for remote monitoring and management

> *Built while developing a multi-strategy trading system processing 200+ markets every 2 seconds with real-time data, machine learning models, and automated execution.*

---

## 🏗️ Architecture

```
Market Data ──→ Filters ──→ Strategies ──→ Signals ──→ Execution
    │                          │              │            │
    ▼                          ▼              ▼            ▼
 WebSocket              BaseStrategy     Aggregator    PaperTrader
 REST API               StrategyRunner   (weighted)    LiveTrader
 Orderbook              Your Logic       (consensus)   Risk Manager
```

```
prediction-market-toolkit/
│
├── core/                    # Engine, strategy framework, signal aggregation
│   ├── engine.py            # Async trading loop with parallel analysis
│   ├── strategy.py          # BaseStrategy ABC + StrategyRunner
│   ├── aggregator.py        # Weighted signal combination
│   └── market_filter.py     # Configurable multi-stage filtering
│
├── data/                    # Market data ingestion
│   ├── websocket.py         # Auto-reconnecting WebSocket stream
│   ├── collector.py         # Gamma API market fetcher
│   ├── orderbook.py         # CLOB orderbook + analytics
│   └── database.py          # SQLite trade/signal storage
│
├── execution/               # Trade execution layer
│   ├── executor.py          # Unified paper/live routing
│   ├── paper_trader.py      # Simulated trading with P&L tracking
│   ├── live_trader.py       # Polymarket CLOB API (py-clob-client)
│   └── risk.py              # Kelly Criterion + drawdown protection
│
├── backtest/                # Historical strategy evaluation
│   ├── engine.py            # Backtest orchestrator
│   ├── replay.py            # Market data replay from SQLite
│   └── simulator.py         # Portfolio simulation
│
├── interface/               # User interfaces
│   └── telegram.py          # Telegram bot (6 commands)
│
├── examples/                # Example strategies + demo bot
│   ├── simple_bot.py        # Ready-to-run demo
│   └── strategies/          # 4 example strategies
│
├── config.py                # Configuration (all from .env)
└── requirements.txt
```

---

## 🚀 Quick Start

### 1. Install

```bash
git clone https://github.com/michealimuse777/prediction-market-toolkit.git
cd prediction-market-toolkit
pip install -r requirements.txt
cp .env.example .env
```

### 2. Run the Demo Bot

```bash
python examples/simple_bot.py
```

This starts a paper trading bot with 3 example strategies (momentum, mean reversion, orderbook imbalance) that scans live Polymarket markets.

### 3. Build Your Own Strategy

```python
from core.strategy import BaseStrategy, Signal

class MyStrategy(BaseStrategy):
    name = "my_strategy"

    def generate_signal(self, market_state):
        price = market_state["price"]
        # Your logic here
        edge = 0.55 - price  # Example: bet YES if price < 0.55
        return Signal.from_value(self.name, edge, confidence=0.7)
```

### 4. Run with Your Strategy

```python
from core.engine import TradingEngine

engine = TradingEngine(
    strategies=[MyStrategy()],
    mode="paper"
)
asyncio.run(engine.start())
```

---

## 🧠 Strategy Framework

Every strategy extends `BaseStrategy` and implements `generate_signal`:

```python
class BaseStrategy(ABC):
    name: str = "base"
    weight: float = 1.0

    @abstractmethod
    def generate_signal(self, market_state: dict) -> Signal:
        """Return a Signal with direction, confidence, and value."""
        pass
```

The `Signal` dataclass carries the output:

```python
@dataclass
class Signal:
    name: str           # Strategy that produced this
    direction: str      # "long", "short", "neutral"
    confidence: float   # 0.0 to 1.0
    value: float        # -1.0 to +1.0
```

**Included example strategies:**

| Strategy | Logic |
|---|---|
| `MomentumStrategy` | Follows price trend direction |
| `MeanReversionStrategy` | Bets extreme prices revert to center |
| `OrderbookImbalanceStrategy` | Follows buy/sell pressure in orderbook |
| `RandomStrategy` | Random signals (pipeline testing) |

---

## 📡 WebSocket Engine

Persistent, auto-reconnecting stream to the Polymarket CLOB:

```python
from data.websocket import MarketStream

async def on_message(data):
    print(f"Trade: {data}")

stream = MarketStream(on_message)
stream.set_tokens(["token_abc", "token_def"])
await stream.connect()  # Auto-reconnects on failure
```

Features:
- Batch subscription (100 tokens per message)
- Exponential backoff on reconnection
- Graceful shutdown handling
- 4MB max message support

---

## 💰 Execution System

```python
from execution.executor import TradeExecutor

executor = TradeExecutor(mode="paper")  # or "live"

# Execute based on analysis
executor.execute_signal({
    "id": "market_123",
    "question": "Will BTC hit $100K?",
    "price": 0.65,
    "edge": 0.08,
    "market": {"clob_token_ids": ["token_abc"]},
})
```

| Component | Purpose |
|---|---|
| `TradeExecutor` | Routes to paper or live, handles cooldowns and limits |
| `PaperTrader` | Virtual balance, position tracking, P&L |
| `LiveTrader` | Polymarket CLOB API via `py-clob-client` |
| `risk.py` | Kelly Criterion sizing, max drawdown halt |

---

## 🧪 Backtesting

```python
from backtest.engine import BacktestEngine
from examples.strategies.momentum import MomentumStrategy

bt = BacktestEngine(
    strategies=[MomentumStrategy()],
    starting_balance=10000,
    min_edge=0.03,
)
results = bt.run(data_path="data/snapshots.db")
# → { ticks_processed, trades_executed, pnl, win_rate, ... }
```

---

## 🤖 Telegram Control

```python
from interface.telegram import TelegramInterface

bot = TelegramInterface(token="BOT_TOKEN", chat_id="CHAT_ID")
bot.set_engine(engine)
bot.launch()
```

| Command | Action |
|---|---|
| `/start` | Welcome + command list |
| `/status` | Engine state, balance, P&L |
| `/trade` | Start the engine |
| `/stop` | Stop the engine |
| `/positions` | Show open positions |
| `/ping` | Health check |

---

## ⚙️ Configuration

All settings via `.env` — see [.env.example](.env.example):

| Setting | Default | Description |
|---|---|---|
| `EXECUTION_MODE` | `paper` | `paper` or `live` |
| `BANKROLL` | `10000` | Starting balance |
| `MIN_EDGE` | `0.05` | Minimum edge to trade |
| `MAX_OPEN_POSITIONS` | `10` | Position limit |
| `ENGINE_CYCLE_SECONDS` | `10` | Loop interval |
| `THREAD_POOL_WORKERS` | `8` | Parallel analysis threads |

---

## 📄 License

MIT — see [LICENSE](LICENSE)
