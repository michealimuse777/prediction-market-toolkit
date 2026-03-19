"""
Telegram Bot — stripped control interface.

Provides basic commands for monitoring and controlling the trading engine.
"""

import logging
from typing import Optional

logger = logging.getLogger("toolkit.telegram")


class TelegramInterface:
    """Telegram bot interface for the trading toolkit.

    Commands:
        /start     — Welcome message
        /status    — Engine status, balance, P&L
        /trade     — Start the trading engine
        /stop      — Stop the trading engine
        /positions — Show open positions

    Usage:
        from interface.telegram import TelegramInterface

        bot = TelegramInterface(token="YOUR_TOKEN", chat_id="YOUR_CHAT_ID")
        bot.start_engine_callback = lambda: engine.start()
        bot.launch()
    """

    def __init__(self, token: str = "", chat_id: str = ""):
        self.token = token
        self.chat_id = chat_id
        self.engine = None
        self.executor = None
        self.start_engine_callback = None
        self.stop_engine_callback = None

    def set_engine(self, engine):
        """Connect the trading engine for status queries."""
        self.engine = engine
        self.executor = getattr(engine, "executor", None)

    def launch(self):
        """Start the Telegram bot (blocking)."""
        if not self.token:
            logger.warning("No TELEGRAM_TOKEN set — Telegram disabled")
            return

        try:
            from telegram import Update
            from telegram.ext import (
                ApplicationBuilder, CommandHandler, ContextTypes,
            )
        except ImportError:
            logger.error(
                "python-telegram-bot not installed. "
                "Run: pip install python-telegram-bot"
            )
            return

        app = ApplicationBuilder().token(self.token).build()

        # Register commands
        app.add_handler(CommandHandler("start", self._cmd_start))
        app.add_handler(CommandHandler("status", self._cmd_status))
        app.add_handler(CommandHandler("trade", self._cmd_trade))
        app.add_handler(CommandHandler("stop", self._cmd_stop))
        app.add_handler(CommandHandler("positions", self._cmd_positions))
        app.add_handler(CommandHandler("ping", self._cmd_ping))

        logger.info("Telegram bot launched with 6 commands")
        app.run_polling()

    async def _cmd_start(self, update, context):
        await update.message.reply_text(
            "🤖 *Prediction Market Toolkit*\n\n"
            "Commands:\n"
            "/status — Engine status\n"
            "/trade — Start trading\n"
            "/stop — Stop trading\n"
            "/positions — Open positions\n"
            "/ping — Health check",
            parse_mode="Markdown",
        )

    async def _cmd_status(self, update, context):
        if not self.engine:
            await update.message.reply_text("⚠️ No engine connected")
            return

        status = self.engine.get_status()
        text = (
            f"📊 *Engine Status*\n\n"
            f"Running: {'✅' if status.get('running') else '❌'}\n"
            f"Cycles: {status.get('cycle_count', 0)}\n"
            f"Mode: {status.get('mode', 'N/A')}\n"
            f"Strategies: {status.get('strategies', 0)}\n"
        )

        exec_status = status.get("executor", {})
        if exec_status:
            text += (
                f"\n💰 *Trading*\n"
                f"Trades: {exec_status.get('session_trades', 0)}\n"
                f"Balance: ${exec_status.get('balance', 0):.2f}\n"
            )
            if "pnl" in exec_status:
                text += f"P&L: ${exec_status['pnl']:+.2f}\n"
            if "win_rate" in exec_status:
                text += f"Win Rate: {exec_status['win_rate']:.1f}%\n"

        await update.message.reply_text(text, parse_mode="Markdown")

    async def _cmd_trade(self, update, context):
        if self.start_engine_callback:
            self.start_engine_callback()
            await update.message.reply_text("🚀 Engine starting...")
        else:
            await update.message.reply_text("⚠️ No engine callback set")

    async def _cmd_stop(self, update, context):
        if self.stop_engine_callback:
            self.stop_engine_callback()
            await update.message.reply_text("🛑 Engine stopped")
        elif self.engine:
            self.engine.running = False
            await update.message.reply_text("🛑 Engine stopped")
        else:
            await update.message.reply_text("⚠️ No engine running")

    async def _cmd_positions(self, update, context):
        if not self.executor:
            await update.message.reply_text("No positions data")
            return

        positions = self.executor.get_positions()
        if not positions:
            await update.message.reply_text("📭 No open positions")
            return

        lines = ["📈 *Open Positions*\n"]
        for token_id, pos in positions.items():
            q = pos.get("question", token_id)[:40]
            side = pos.get("side", "?").upper()
            entry = pos.get("entry_price", 0)
            lines.append(f"• {q}\n  {side} @ {entry:.3f}")

        await update.message.reply_text("\n".join(lines), parse_mode="Markdown")

    async def _cmd_ping(self, update, context):
        await update.message.reply_text("✅ Bot alive")
