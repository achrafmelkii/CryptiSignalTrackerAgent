"""Entry point for the CryptoSignalAgent application."""

from __future__ import annotations

import json
import logging
import time
from pathlib import Path
from typing import Dict, List

from data_fetcher import DataFetcher
from notifier import Notifier, build_notifier
from profit_tracker import ProfitTracker
from signal_generator import generate_signal
from storage import TradeStorage, build_storage

LOG_PATH = Path("logs/agent.log")
LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    handlers=[
        logging.FileHandler(LOG_PATH),
        logging.StreamHandler(),
    ],
)
LOGGER = logging.getLogger("CryptoSignalAgent")


class CryptoSignalAgent:
    def __init__(self, config: Dict) -> None:
        self.config = config
        self.fetcher = DataFetcher(exchange_id=config.get("exchange", "binance"))
        trade_settings = config.get("trade_settings", {})
        self.tracker = ProfitTracker(
            target_daily_profit=config.get("target_daily_profit", 10.0),
            base_order_size_usd=float(trade_settings.get("base_order_size_usd", 100.0)),
            max_open_positions=int(trade_settings.get("max_open_positions", 1)),
        )
        self.notifier: Notifier = build_notifier(config)
        self.storage: TradeStorage | None = build_storage(config)

    def process_symbol(self, symbol: str, interval: str, limit: int = 150) -> None:
        LOGGER.info("Processing %s (%s)", symbol, interval)
        ohlcv = self.fetcher.fetch_ohlcv(symbol, timeframe=interval, limit=limit)
        price = self.fetcher.fetch_latest_price(symbol)

        decision = generate_signal(symbol=symbol, ohlcv=ohlcv, price=price, tracker=self.tracker)
        profit_delta = self.tracker.record_signal(symbol, decision.action, price)

        LOGGER.info(
            "Decision => %s | action=%s | price=%.2f | RSI=%.2f | progress=%s",
            symbol,
            decision.action,
            price,
            decision.rsi,
            decision.profit_progress,
        )

        self.notifier.notify(decision, profit_delta)
        if self.storage:
            self.storage.record(decision, profit_delta)

    def run_loop(self) -> None:
        interval = self.config.get("time_interval", "5m")
        pairs: List[str] = self.config.get("trading_pairs", ["BTC/USDT"])
        loop_seconds = int(self.config.get("loop_interval_seconds", 300))

        LOGGER.info("Starting loop with %s interval and %d second cycle", interval, loop_seconds)
        while True:
            for symbol in pairs:
                try:
                    self.process_symbol(symbol, interval)
                except Exception as exc:  # noqa: BLE001
                    LOGGER.exception("Error processing %s: %s", symbol, exc)
            LOGGER.info("Sleeping for %d seconds", loop_seconds)
            time.sleep(loop_seconds)


def load_config(path: Path) -> Dict:
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def main() -> None:
    config_path = Path("config.json")
    config = load_config(config_path)
    agent = CryptoSignalAgent(config)

    try:
        agent.run_loop()
    except KeyboardInterrupt:
        LOGGER.info("Shutdown requested by user")


if __name__ == "__main__":
    main()
