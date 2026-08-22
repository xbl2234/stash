"""Fair-value probability model for 5-minute crypto up/down markets.

Polymarket's 5-minute BTC/ETH "up or down" markets resolve YES if the
reference price at market close is strictly above the price at market
open. Treating the underlying as a driftless geometric Brownian motion
over the (short) remaining window gives a closed-form fair probability
for that event -- the same "digital option" logic used to price binary
options (the d2 term from Black-Scholes), applied here with the crypto's
own realized volatility instead of an implied one.

This is a model of fair value, not a guarantee: it assumes zero drift
(reasonable over 5 minutes) and that realized volatility over the last
few minutes is a decent estimate of volatility over the next few. Both
assumptions can and do fail, which is exactly what min_edge thresholds
and position sizing in strategy/ are for.
"""

from __future__ import annotations

import math


def norm_cdf(x: float) -> float:
    """Standard normal CDF via the error function (no scipy dependency)."""
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def fair_probability_up(
    open_price: float,
    current_price: float,
    sigma_annual: float,
    seconds_remaining: float,
) -> float:
    """P(S_T > S_open) under zero-drift GBM, given the market is still open.

    open_price: reference price the market opened/struck at (S_0)
    current_price: latest underlying price (S_t)
    sigma_annual: annualized volatility of log returns (e.g. 0.5 = 50%/yr)
    seconds_remaining: time left in the market window, in seconds
    """
    if open_price <= 0 or current_price <= 0:
        raise ValueError("prices must be positive")
    if seconds_remaining <= 0 or sigma_annual <= 0:
        return 1.0 if current_price > open_price else 0.0

    t_years = seconds_remaining / (365.0 * 24.0 * 3600.0)
    variance = sigma_annual ** 2 * t_years
    stdev = math.sqrt(variance)
    z = (math.log(current_price / open_price) - 0.5 * variance) / stdev
    return norm_cdf(z)
