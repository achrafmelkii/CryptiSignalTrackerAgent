"""Data access layer for retrieving cryptocurrency market data."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import List

import ccxt  # type: ignore
import pandas as pd

LOGGER = logging.getLogger(__name__)


@dataclass
class MarketCandle:
    """Represents a single OHLCV datapoint."""

    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float


class DataFetcher:
    """Wraps ccxt to fetch OHLCV data and convert it into pandas structures."""

    def __init__(self, exchange_id: str = "binance", enable_rate_limit: bool = True) -> None:
        if not hasattr(ccxt, exchange_id):
            raise ValueError(f"Exchange '{exchange_id}' is not supported by ccxt.")

        exchange_cls = getattr(ccxt, exchange_id)
        self.exchange = exchange_cls({"enableRateLimit": enable_rate_limit})
        LOGGER.info("Initialised data fetcher for %s", exchange_id)

    def fetch_ohlcv(self, symbol: str, timeframe: str, limit: int = 200) -> pd.DataFrame:
        """Fetch raw OHLCV data and return a DataFrame with utc timestamps."""
        LOGGER.debug("Fetching OHLCV: symbol=%s timeframe=%s limit=%d", symbol, timeframe, limit)
        raw: List[List[float]] = self.exchange.fetch_ohlcv(symbol, timeframe=timeframe, limit=limit)
        if not raw:
            raise RuntimeError(f"No OHLCV data returned for {symbol} ({timeframe}).")

        df = pd.DataFrame(raw, columns=["timestamp", "open", "high", "low", "close", "volume"])
        df["datetime"] = pd.to_datetime(df["timestamp"], unit="ms", utc=True)
        df.set_index("datetime", inplace=True)
        df.drop(columns=["timestamp"], inplace=True)
        LOGGER.debug("Fetched %d rows for %s", len(df), symbol)
        return df

    def fetch_latest_price(self, symbol: str) -> float:
        """Return the latest ticker close price for a symbol."""
        ticker = self.exchange.fetch_ticker(symbol)
        price = float(ticker.get("last") or ticker.get("close"))
        LOGGER.debug("Latest price for %s: %.2f", symbol, price)
        return price
