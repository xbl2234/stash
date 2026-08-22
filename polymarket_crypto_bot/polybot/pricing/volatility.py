"""Realized volatility estimation from recent price data."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Optional

SECONDS_PER_YEAR = 365.0 * 24.0 * 3600.0


@dataclass
class EwmaVolEstimator:
    """Annualized EWMA volatility of log returns, updated tick by tick.

    halflife_seconds controls how fast the estimate reacts; a short
    halflife (close to the 5-minute window itself) tracks the current
    regime closely at the cost of a noisier estimate. It is deliberately
    kept as *per-second* variance internally so unevenly-spaced updates
    (e.g. one tick every few seconds) are weighted correctly.
    """

    halflife_seconds: float = 300.0
    _last_price: Optional[float] = field(default=None, repr=False)
    _last_ts: Optional[float] = field(default=None, repr=False)
    _variance_per_sec: float = field(default=0.0, repr=False)
    _initialized: bool = field(default=False, repr=False)

    def update(self, timestamp: float, price: float) -> float:
        """Feed a new (timestamp, price) sample; return the current
        annualized sigma estimate."""
        if price <= 0:
            raise ValueError("price must be positive")
        if self._last_price is not None and self._last_ts is not None:
            dt = timestamp - self._last_ts
            if dt > 0:
                log_ret = math.log(price / self._last_price)
                sq_ret_per_sec = (log_ret ** 2) / dt
                decay = math.exp(-dt / self.halflife_seconds * math.log(2))
                if not self._initialized:
                    self._variance_per_sec = sq_ret_per_sec
                    self._initialized = True
                else:
                    self._variance_per_sec = (
                        decay * self._variance_per_sec + (1 - decay) * sq_ret_per_sec
                    )
        self._last_price = price
        self._last_ts = timestamp
        return self.annualized_sigma

    @property
    def annualized_sigma(self) -> float:
        return math.sqrt(max(self._variance_per_sec, 0.0) * SECONDS_PER_YEAR)
