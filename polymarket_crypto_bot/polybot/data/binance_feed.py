"""Public Binance market data (no API key required) for the underlying
crypto reference price and recent history used to estimate realized
volatility. Swap this module out for Coinbase/Kraken/etc. if that's a
closer match to whatever reference price Polymarket's UMA resolution
oracle actually uses for a given market -- check the market's rules
before assuming Binance is the source of truth."""

from __future__ import annotations

from typing import List, Tuple

import requests

BASE_URL = "https://api.binance.com"


def get_current_price(symbol: str = "BTCUSDT") -> float:
    resp = requests.get(f"{BASE_URL}/api/v3/ticker/price", params={"symbol": symbol}, timeout=5)
    resp.raise_for_status()
    return float(resp.json()["price"])


def get_recent_klines(
    symbol: str = "BTCUSDT", interval: str = "1m", limit: int = 60
) -> List[Tuple[float, float]]:
    """Return (close_time_seconds, close_price) tuples, oldest first."""
    resp = requests.get(
        f"{BASE_URL}/api/v3/klines",
        params={"symbol": symbol, "interval": interval, "limit": limit},
        timeout=5,
    )
    resp.raise_for_status()
    out = []
    for row in resp.json():
        close_time_ms, close_price = row[6], row[4]
        out.append((close_time_ms / 1000.0, float(close_price)))
    return out
