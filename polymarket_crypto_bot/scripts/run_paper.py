#!/usr/bin/env python3
"""Paper-trading loop skeleton against LIVE Polymarket + Binance data.

No real orders are placed -- this only reads public market data and
simulates fills via PaperBroker. That said, it needs one thing verified
before it's useful: the Gamma API market object's field names for a
5-minute crypto market (its open price, its close timestamp, and its
YES token id) are not guaranteed stable, and this script's parsing is a
best-effort guess. Run it, print a raw market object, and adjust
`_parse_market` to match what you actually get back before trusting the
output.

Usage: python scripts/run_paper.py
"""

import sys
import time

sys.path.insert(0, __file__.rsplit("/scripts/", 1)[0])

from polybot.bot import BotConfig, TradingBot  # noqa: E402
from polybot.data import polymarket_feed  # noqa: E402
from polybot.execution.paper_broker import PaperBroker  # noqa: E402
from polybot.logging_setup import setup_logging  # noqa: E402


def _parse_market(raw: dict):
    """Best-effort extraction of (market_id, token_id_yes, open_price,
    close_ts) from a Gamma API market object. VERIFY THESE FIELD NAMES
    against a live response for your target market before relying on
    this in production -- Polymarket's schema has changed before."""
    import json

    market_id = raw.get("id") or raw.get("conditionId")
    token_ids = raw.get("clobTokenIds")
    if isinstance(token_ids, str):
        token_ids = json.loads(token_ids)
    token_id_yes = token_ids[0] if token_ids else None
    close_ts = None
    if raw.get("endDate"):
        from dateutil import parser as dtparser

        close_ts = dtparser.isoparse(raw["endDate"]).timestamp()
    outcome_prices = raw.get("outcomePrices")
    if isinstance(outcome_prices, str):
        outcome_prices = json.loads(outcome_prices)
    open_price = None  # Gamma doesn't expose the strike directly; see note below.
    return market_id, token_id_yes, open_price, close_ts


def main() -> None:
    setup_logging()
    config = BotConfig()
    broker = PaperBroker(starting_bankroll=1000.0)
    bot = TradingBot(config, broker)

    markets = polymarket_feed.find_crypto_5m_markets()
    if not markets:
        print("no active markets found -- check the `query_tag` in find_crypto_5m_markets")
        return

    print(f"found {len(markets)} candidate markets; inspect one below to verify field names:")
    print(markets[0])

    # NOTE: this loop is left intentionally minimal. Polymarket's 5-minute
    # markets need their *open* (strike) price to compute fair value, and
    # that isn't reliably present on the Gamma market object -- you
    # generally need to capture it yourself the moment a new window opens
    # (e.g. from the underlying feed) and hold it in memory per market_id
    # for that window's duration. Wire that capture step in here once
    # you've confirmed the market's exact open/close cadence from the
    # site or its rules text.
    print("skeleton only -- see the NOTE in this file before running this unattended.")


if __name__ == "__main__":
    main()
