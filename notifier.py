"""Notification utilities for trade signals."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Protocol

import requests

from signal_generator import SignalDecision

LOGGER = logging.getLogger(__name__)


class Notifier(Protocol):
    def notify(self, decision: SignalDecision, profit_delta: float) -> None:
        ...


@dataclass
class ConsoleNotifier:
    def notify(self, decision: SignalDecision, profit_delta: float) -> None:
        LOGGER.info(
            "Signal => %s | action=%s | price=%.2f | RSI=%.2f | profit=%+.2f | progress=%s",
            decision.symbol,
            decision.action.upper(),
            decision.price,
            decision.rsi,
            profit_delta,
            decision.profit_progress,
        )
        print(
            f"[{decision.symbol}] {decision.action.upper()} at {decision.price:.2f} "
            f"| RSI {decision.rsi:.2f} | profit {profit_delta:+.2f} | {decision.profit_progress}"
        )


@dataclass
class TelegramNotifier:
    token: str
    chat_id: str

    def notify(self, decision: SignalDecision, profit_delta: float) -> None:
        url = f"https://api.telegram.org/bot{self.token}/sendMessage"
        message = (
            f"Signal: {decision.symbol}\n"
            f"Action: {decision.action.upper()}\n"
            f"Price: {decision.price:.2f}\n"
            f"RSI: {decision.rsi:.2f}\n"
            f"Reasons: {', '.join(decision.reasons)}\n"
            f"Profit Δ: {profit_delta:+.2f}\n"
            f"Progress: {decision.profit_progress}"
        )
        response = requests.post(url, data={"chat_id": self.chat_id, "text": message}, timeout=10)
        if not response.ok:
            LOGGER.error("Failed to send Telegram message: %s", response.text)


def build_notifier(config: dict) -> Notifier:
    notif_cfg = config.get("notification", {"type": "console"})
    notif_type = notif_cfg.get("type", "console").lower()

    if notif_type == "telegram":
        token = notif_cfg.get("bot_token")
        chat_id = notif_cfg.get("chat_id")
        if not token or not chat_id:
            raise ValueError("Telegram notifier requires 'bot_token' and 'chat_id'.")
        return TelegramNotifier(token=token, chat_id=chat_id)

    return ConsoleNotifier()
