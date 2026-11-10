<div align="center">

# 🔮 Prediction Market Toolkit

**A Python toolkit for researching and paper-testing prediction-market strategies**

A modular Python codebase for fetching [Polymarket](https://polymarket.com) market data, composing strategy signals, and simulating trades locally. It is designed as an educational and experimentation project, with paper trading as the supported default.

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://python.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

</div>

---

## ⚡ What It Does

- **Market data ingestion** through REST and WebSocket clients
- **Pluggable strategy framework** — write strategies, not boilerplate
- **Signal aggregation** with configurable weights and consensus
- **Paper-trading execution** with virtual balances, position limits, and P&L tracking
- **Risk-control examples** including capped sizing, cooldowns, trade limits, and drawdown checks
- **Backtesting utilities** for evaluating strategies against local historical data
- **Optional Telegram interface** for inspecting a running local engine

> **Scope:** This is a research and paper-trading toolkit. Example strategies, backtests, and simulated P&L do not demonstrate profitability or predict future results.

---

## 🏗️ Architecture

```
Market Data ──→ Filters ──→ Strategies ──→ Signals ──→ Execution
    │                          │              │            │
    ▼                          ▼              ▼            ▼
 WebSocket              BaseStrategy     Aggregator    PaperTrader
 REST API               StrategyRunner   (weighted)    CLOB adapter
 Orderbook              Your Logic       (consensus)   Risk controls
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
├── execution/               # Paper execution and optional CLOB adapter
│   ├── executor.py          # Paper routing; experimental CLOB mode
│   ├── paper_trader.py      # Simulated trading with P&L tracking
│   ├── live_trader.py       # Experimental Polymarket CLOB adapter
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

This starts a paper-trading bot with three example strategies (momentum, mean reversion, and orderbook imbalance). It can fetch current Polymarket market data while keeping all trades simulated.

## Paper Mode and Risk Controls

`EXECUTION_MODE=paper` is the default and supported path. The demo keeps a virtual balance and records simulated positions; it does not place orders or establish a track record.

The repository includes examples of capped position sizing, cooldowns, daily trade limits, open-position limits, and drawdown checks. They are safeguards to inspect and adapt—not a guarantee against loss. Before relying on a strategy, validate assumptions such as data quality, market liquidity, fees, slippage, and resolution rules.

> The `live_trader.py` adapter is an experimental integration point and is not a supported live-trading workflow. It requires separate credentials and dependencies. Do not use it with real funds based on this repository alone.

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

executor = TradeExecutor(mode="paper")  # supported default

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
| `TradeExecutor` | Runs paper trades and applies cooldowns and limits |
| `PaperTrader` | Virtual balance, position tracking, P&L |
| `LiveTrader` | Experimental CLOB adapter; not part of the supported quick start |
| `risk.py` | Example capped sizing and drawdown checks |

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
