"""Backtest the GBM-edge strategy over historical underlying price data.

Historical Polymarket orderbook data isn't bundled here, so this engine
synthesizes a market-maker quote from the same price series: a spread
around a (possibly lagged/biased) view of fair value. That lets you see
how much of the model's edge survives realistic frictions, and -- with
mm_lag_bias=0 -- confirms the strategy correctly finds *no* edge against
a quote that already prices the model fairly (no free lunch by
construction). For a real edge estimate, replace synth_quote's output
with recorded historical Polymarket quotes if you have them.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from polybot.pricing.gbm import fair_probability_up
from polybot.pricing.volatility import EwmaVolEstimator
from polybot.strategy.edge import MarketQuote, evaluate_edge
from polybot.strategy.sizing import size_position


@dataclass
class Trade:
    window_start: float
    side: str
    price: float
    contracts: float
    fair_prob: float
    outcome_up: bool
    pnl: float


@dataclass
class BacktestResult:
    trades: List[Trade] = field(default_factory=list)
    ending_bankroll: float = 0.0

    @property
    def total_pnl(self) -> float:
        return sum(t.pnl for t in self.trades)

    @property
    def win_rate(self) -> float:
        if not self.trades:
            return 0.0
        return sum(1 for t in self.trades if t.pnl > 0) / len(self.trades)


def synth_quote(fair_up: float, spread: float, mm_lag_bias: float) -> MarketQuote:
    """A synthetic market-maker quote centered on a (possibly lagged or
    biased) view of fair value, so the backtest can measure edge net of a
    realistic spread even without recorded historical Polymarket quotes.
    mm_lag_bias > 0 means the market is overpricing YES relative to the
    model (edge on NO); < 0 means the opposite.
    """
    mid_up = min(max(fair_up + mm_lag_bias, 0.01), 0.99)
    yes_ask = min(mid_up + spread / 2, 0.99)
    no_ask = min((1 - mid_up) + spread / 2, 0.99)
    yes_bid = max(1 - no_ask, 0.01)
    no_bid = max(1 - yes_ask, 0.01)
    return MarketQuote(yes_bid=yes_bid, yes_ask=yes_ask, no_bid=no_bid, no_ask=no_ask)


def run_backtest(
    price_series: List[Tuple[float, float]],
    window_seconds: float = 300.0,
    decision_interval_seconds: float = 30.0,
    starting_bankroll: float = 1000.0,
    min_edge: float = 0.02,
    kelly_multiplier: float = 0.25,
    max_fraction_per_trade: float = 0.05,
    spread: float = 0.02,
    mm_lag_bias: float = 0.0,
    vol_halflife_seconds: float = 300.0,
    default_sigma: float = 0.5,
) -> BacktestResult:
    """price_series: list of (timestamp_seconds, price), sorted ascending.
    Splits the series into consecutive `window_seconds` windows (mirroring
    a Polymarket 5-minute market's open->close), and on each window checks
    for a tradeable edge every `decision_interval_seconds`, taking at most
    one trade per window (first edge found).
    """
    vol_est = EwmaVolEstimator(halflife_seconds=vol_halflife_seconds)
    bankroll = starting_bankroll
    result = BacktestResult()

    if not price_series:
        result.ending_bankroll = bankroll
        return result

    start_ts = price_series[0][0]
    end_ts = price_series[-1][0]
    idx = 0

    def price_at(ts: float) -> Optional[float]:
        nonlocal idx
        while idx + 1 < len(price_series) and price_series[idx + 1][0] <= ts:
            idx += 1
        if price_series[idx][0] > ts:
            return None
        return price_series[idx][1]

    window_start = start_ts
    open_price = price_at(window_start)

    while window_start + window_seconds <= end_ts:
        window_end = window_start + window_seconds
        for ts, px in price_series:
            if window_start <= ts <= window_end:
                vol_est.update(ts, px)

        decision_ts = window_start + decision_interval_seconds
        traded = False
        while decision_ts < window_end and not traded:
            current_price = price_at(decision_ts)
            if current_price is not None and open_price:
                seconds_remaining = window_end - decision_ts
                sigma = vol_est.annualized_sigma or default_sigma
                fair_up = fair_probability_up(open_price, current_price, sigma, seconds_remaining)
                quote = synth_quote(fair_up, spread, mm_lag_bias)
                edge_res = evaluate_edge(
                    open_price, current_price, sigma, seconds_remaining, quote, min_edge
                )
                if edge_res.side != "NONE":
                    win_prob = (
                        edge_res.fair_prob_up if edge_res.side == "YES" else 1 - edge_res.fair_prob_up
                    )
                    sizing = size_position(
                        win_prob, edge_res.entry_price, bankroll, kelly_multiplier, max_fraction_per_trade
                    )
                    if sizing.contracts > 0:
                        close_price = price_at(window_end) or current_price
                        outcome_up = close_price > open_price
                        won = (edge_res.side == "YES" and outcome_up) or (
                            edge_res.side == "NO" and not outcome_up
                        )
                        payout = sizing.contracts if won else 0.0
                        pnl = payout - sizing.stake_amount
                        bankroll += pnl
                        result.trades.append(
                            Trade(
                                window_start,
                                edge_res.side,
                                edge_res.entry_price,
                                sizing.contracts,
                                edge_res.fair_prob_up,
                                outcome_up,
                                pnl,
                            )
                        )
                        traded = True
            decision_ts += decision_interval_seconds

        window_start = window_end
        open_price = price_at(window_start)

    result.ending_bankroll = bankroll
    return result
