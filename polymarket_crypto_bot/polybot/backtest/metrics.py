"""Simple performance metrics for a backtest's trade list."""

from __future__ import annotations

import math
from typing import List


def sharpe_like(pnls: List[float]) -> float:
    """Mean PnL per trade over its stdev -- not annualized, just a
    per-trade risk-adjusted return figure for comparing configs."""
    if len(pnls) < 2:
        return 0.0
    mean = sum(pnls) / len(pnls)
    var = sum((p - mean) ** 2 for p in pnls) / (len(pnls) - 1)
    stdev = math.sqrt(var)
    return mean / stdev if stdev > 0 else 0.0


def max_drawdown(pnls: List[float], starting_bankroll: float) -> float:
    """Largest peak-to-trough fractional decline in equity across the
    trade sequence."""
    equity = starting_bankroll
    peak = starting_bankroll
    worst = 0.0
    for p in pnls:
        equity += p
        peak = max(peak, equity)
        dd = (peak - equity) / peak if peak > 0 else 0.0
        worst = max(worst, dd)
    return worst
