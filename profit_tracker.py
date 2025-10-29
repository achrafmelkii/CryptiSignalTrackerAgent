"""Tracks paper-trading profit towards the daily target."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict


@dataclass
class OpenPosition:
    entry_price: float
    quantity: float
    opened_at: datetime = field(default_factory=lambda: datetime.now(tz=timezone.utc))


class ProfitTracker:
    """Maintains a simple PnL model for the agent."""

    def __init__(
        self,
        target_daily_profit: float,
        base_order_size_usd: float,
        max_open_positions: int,
    ) -> None:
        self.target_daily_profit = target_daily_profit
        self.base_order_size_usd = base_order_size_usd
        self.max_open_positions = max_open_positions
        self.daily_profit = 0.0
        self.positions: Dict[str, OpenPosition] = {}
        self.reset_timestamp = datetime.now(tz=timezone.utc)

    def reset_daily_if_needed(self) -> None:
        now = datetime.now(tz=timezone.utc)
        if now.date() != self.reset_timestamp.date():
            self.daily_profit = 0.0
            self.positions.clear()
            self.reset_timestamp = now

    def progress_ratio(self) -> float:
        if self.target_daily_profit <= 0:
            return 0.0
        return max(0.0, min(1.0, self.daily_profit / self.target_daily_profit))

    def estimated_progress_string(self) -> str:
        ratio = self.progress_ratio() * 100
        return f"{self.daily_profit:.2f} USD ({ratio:.1f}% of target)"

    def record_signal(self, symbol: str, action: str, price: float) -> float:
        """Update PnL based on a signal and return the profit impact."""
        self.reset_daily_if_needed()

        if action.lower() == "buy":
            if not self.can_open_new_position():
                return 0.0
            quantity = self.base_order_size_usd / price if price else 0.0
            self.positions[symbol] = OpenPosition(entry_price=price, quantity=quantity)
            return 0.0

        if action.lower() == "sell" and symbol in self.positions:
            position = self.positions.pop(symbol)
            profit = (price - position.entry_price) * position.quantity
            self.daily_profit += profit
            return profit

        return 0.0

    def has_open_position(self, symbol: str) -> bool:
        return symbol in self.positions

    def can_open_new_position(self) -> bool:
        if self.max_open_positions <= 0:
            return True
        return len(self.positions) < self.max_open_positions
