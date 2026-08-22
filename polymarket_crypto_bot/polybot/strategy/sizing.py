"""Fractional-Kelly position sizing for binary Polymarket contracts."""

from __future__ import annotations

from dataclasses import dataclass


def kelly_fraction(win_prob: float, price: float) -> float:
    """Fraction of bankroll to stake on a contract that costs `price` and
    pays $1 if the event (probability `win_prob`) happens.

    Full Kelly for a binary bet with net odds b = (1-price)/price is:
        f* = win_prob - (1 - win_prob) * price / (1 - price)
    Clamped to [0, 1]; returns 0 for non-positive-EV bets or degenerate
    prices (0 or 1, where there's nothing left to size).
    """
    if not (0.0 < price < 1.0):
        return 0.0
    if not (0.0 <= win_prob <= 1.0):
        raise ValueError("win_prob must be in [0, 1]")
    f = win_prob - (1.0 - win_prob) * price / (1.0 - price)
    return max(0.0, min(1.0, f))


@dataclass
class SizingResult:
    stake_fraction: float
    stake_amount: float
    contracts: float


def size_position(
    win_prob: float,
    price: float,
    bankroll: float,
    kelly_multiplier: float = 0.25,
    max_fraction_per_trade: float = 0.05,
) -> SizingResult:
    """Fractional-Kelly stake, hard-capped by max_fraction_per_trade.

    Full Kelly is provably optimal for long-run growth only if win_prob
    is exactly right; since it's a model estimate, always trade a
    fraction of it (kelly_multiplier, e.g. 0.25) and keep a hard cap so a
    single mis-estimated edge can't blow up the bankroll.
    """
    f_full = kelly_fraction(win_prob, price)
    f = min(f_full * kelly_multiplier, max_fraction_per_trade)
    stake = f * bankroll
    contracts = stake / price if price > 0 else 0.0
    return SizingResult(f, stake, contracts)
