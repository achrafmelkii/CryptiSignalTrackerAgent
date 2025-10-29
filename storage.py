"""Optional SQLite storage for signal history."""

from __future__ import annotations

import logging
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from signal_generator import SignalDecision

LOGGER = logging.getLogger(__name__)


@dataclass
class TradeStorage:
    db_path: Path

    def __post_init__(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS trade_signals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    symbol TEXT NOT NULL,
                    action TEXT NOT NULL,
                    price REAL NOT NULL,
                    rsi REAL,
                    reasons TEXT,
                    profit_delta REAL,
                    progress TEXT
                )
                """
            )
            conn.commit()
        LOGGER.info("SQLite storage ready at %s", self.db_path)

    def record(self, decision: SignalDecision, profit_delta: float) -> None:
        timestamp = datetime.now(tz=timezone.utc).isoformat()
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO trade_signals (timestamp, symbol, action, price, rsi, reasons, profit_delta, progress)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    timestamp,
                    decision.symbol,
                    decision.action,
                    decision.price,
                    decision.rsi,
                    "; ".join(decision.reasons),
                    profit_delta,
                    decision.profit_progress,
                ),
            )
            conn.commit()


def build_storage(config: dict) -> Optional[TradeStorage]:
    storage_cfg = config.get("storage", {})
    if not storage_cfg.get("enabled", False):
        return None

    db_path = Path(storage_cfg.get("db_path", "data/trades.db"))
    return TradeStorage(db_path=db_path)
