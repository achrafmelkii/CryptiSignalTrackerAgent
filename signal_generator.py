"""Signal generation logic combining multiple indicators."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

import pandas as pd

from indicators import calculate_macd, calculate_rsi, calculate_sma
from profit_tracker import ProfitTracker


@dataclass
class SignalDecision:
    symbol: str
    action: str
    price: float
    rsi: float
    sma_short: float
    sma_long: float
    macd: float
    macd_signal: float
    reasons: List[str] = field(default_factory=list)
    profit_progress: str = ""


def _dynamic_rsi_thresholds(progress_ratio: float) -> tuple[float, float]:
    adjustment = (0.5 - progress_ratio) * 10.0
    buy_threshold = max(20.0, min(40.0, 30.0 + adjustment))
    sell_threshold = max(60.0, min(80.0, 70.0 - adjustment))
    return buy_threshold, sell_threshold


def generate_signal(
    symbol: str,
    ohlcv: pd.DataFrame,
    price: float,
    tracker: ProfitTracker,
    short_ma_period: int = 20,
    long_ma_period: int = 50,
) -> SignalDecision:
    closes = ohlcv["close"]

    rsi_series = calculate_rsi(closes, period=14)
    sma_short_series = calculate_sma(closes, short_ma_period)
    sma_long_series = calculate_sma(closes, long_ma_period)
    macd_line, macd_signal, _ = calculate_macd(closes)

    rsi_value = float(rsi_series.iloc[-1])
    sma_short = float(sma_short_series.iloc[-1])
    sma_long = float(sma_long_series.iloc[-1])
    macd_value = float(macd_line.iloc[-1])
    macd_signal_value = float(macd_signal.iloc[-1])

    progress_ratio = tracker.progress_ratio()
    buy_threshold, sell_threshold = _dynamic_rsi_thresholds(progress_ratio)

    action = "hold"
    reasons: List[str] = []

    if rsi_value <= buy_threshold:
        action = "buy"
        reasons.append(f"RSI {rsi_value:.2f} <= {buy_threshold:.2f}")
    elif rsi_value >= sell_threshold:
        action = "sell"
        reasons.append(f"RSI {rsi_value:.2f} >= {sell_threshold:.2f}")
    else:
        trend_up = sma_short > sma_long
        macd_bullish = macd_value > macd_signal_value
        macd_bearish = macd_value < macd_signal_value

        if trend_up and macd_bullish:
            action = "buy"
            reasons.append("SMA trend up and MACD bullish")
        elif (not trend_up) and macd_bearish:
            action = "sell"
            reasons.append("SMA trend down and MACD bearish")
        else:
            reasons.append("Indicators neutral")

    decision = SignalDecision(
        symbol=symbol,
        action=action,
        price=price,
        rsi=rsi_value,
        sma_short=sma_short,
        sma_long=sma_long,
        macd=macd_value,
        macd_signal=macd_signal_value,
        reasons=reasons,
        profit_progress=tracker.estimated_progress_string(),
    )
    return decision
