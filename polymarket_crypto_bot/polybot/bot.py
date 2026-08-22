"""Live/paper trading loop for Polymarket 5-minute crypto up/down markets.

TradingBot only ever talks to a PaperBroker here -- run it via
scripts/run_paper.py (safe, no real orders placed). Wiring a
LiveClobClient in the broker's place is a deliberate, separate step; see
polybot/execution/clob_client.py for what that requires.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from typing import Optional

from polybot.data import binance_feed, polymarket_feed
from polybot.execution.paper_broker import PaperBroker
from polybot.pricing.volatility import EwmaVolEstimator
from polybot.risk.limits import RiskLimits, RiskManager
from polybot.strategy.edge import MarketQuote, evaluate_edge
from polybot.strategy.sizing import size_position

logger = logging.getLogger("polybot")


@dataclass
class BotConfig:
    underlying_symbol: str = "BTCUSDT"
    window_seconds: float = 300.0
    poll_seconds: float = 5.0
    min_edge: float = 0.03
    kelly_multiplier: float = 0.25
    max_fraction_per_trade: float = 0.05
    vol_halflife_seconds: float = 300.0
    risk_limits: RiskLimits = field(default_factory=RiskLimits)


class TradingBot:
    """Ties together data, model, sizing, and risk checks around a single
    broker instance (paper or live)."""

    def __init__(self, config: BotConfig, broker: PaperBroker):
        self.config = config
        self.broker = broker
        self.risk = RiskManager(config.risk_limits)
        self.vol_est = EwmaVolEstimator(halflife_seconds=config.vol_halflife_seconds)

    def step(self, market_id: str, token_id_yes: str, open_price: float, window_close_ts: float) -> None:
        """Evaluate one market once: fetch the latest underlying price and
        the market's orderbook, check for edge, and open a paper position
        if the edge clears risk limits. Call this on a poll loop for each
        currently-open market."""
        now = time.time()
        current_price = binance_feed.get_current_price(self.config.underlying_symbol)
        self.vol_est.update(now, current_price)
        sigma = self.vol_est.annualized_sigma or 0.5
        seconds_remaining = window_close_ts - now
        if seconds_remaining <= 0:
            return

        book = polymarket_feed.get_order_book(token_id_yes)
        best_bid, best_ask = polymarket_feed.best_quotes(book)
        quote = MarketQuote(yes_bid=best_bid, yes_ask=best_ask, no_bid=1 - best_ask, no_ask=1 - best_bid)

        edge_res = evaluate_edge(open_price, current_price, sigma, seconds_remaining, quote, self.config.min_edge)
        if edge_res.side == "NONE":
            logger.debug("no edge on %s: fair_up=%.4f", market_id, edge_res.fair_prob_up)
            return

        win_prob = edge_res.fair_prob_up if edge_res.side == "YES" else 1 - edge_res.fair_prob_up
        sizing = size_position(
            win_prob,
            edge_res.entry_price,
            self.broker.bankroll,
            self.config.kelly_multiplier,
            self.config.max_fraction_per_trade,
        )
        ok, reason = self.risk.can_trade(sizing.stake_amount)
        if not ok:
            logger.info("risk check blocked trade on %s: %s", market_id, reason)
            return

        fill = self.broker.open_position(market_id, edge_res.side, edge_res.entry_price, sizing.contracts, now)
        self.risk.record_open()
        logger.info(
            "opened %s %s @ %.3f x%.2f (edge=%.3f, fair=%.3f)",
            market_id, fill.side, fill.price, fill.contracts, edge_res.edge, edge_res.fair_prob_up,
        )

    def resolve(self, market_id: str, outcome_up: bool) -> None:
        pnl = self.broker.resolve_market(market_id, outcome_up)
        self.risk.record_close(pnl)
        logger.info("resolved %s outcome_up=%s pnl=%.2f bankroll=%.2f", market_id, outcome_up, pnl, self.broker.bankroll)
