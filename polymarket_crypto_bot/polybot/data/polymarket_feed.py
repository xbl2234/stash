"""Public Polymarket market discovery (Gamma API) and orderbook (CLOB
API) -- both are read-only, unauthenticated endpoints.

Polymarket's slugs/tags for the 5-minute BTC/ETH up-or-down markets have
changed before and will likely change again. Treat `find_crypto_5m_markets`
as a starting point: fetch a live sample from the endpoint below and
check which of `tag`, `slug`, or `question` actually match the current
site before relying on it in a script.
"""

from __future__ import annotations

from typing import Dict, List, Tuple

import requests

GAMMA_URL = "https://gamma-api.polymarket.com"
CLOB_URL = "https://clob.polymarket.com"


def find_crypto_5m_markets(query_tag: str = "bitcoin-up-or-down") -> List[dict]:
    """Look up currently active short-duration crypto up/down markets."""
    resp = requests.get(
        f"{GAMMA_URL}/markets",
        params={"active": "true", "closed": "false", "tag": query_tag, "limit": 50},
        timeout=5,
    )
    resp.raise_for_status()
    return resp.json()


def get_order_book(token_id: str) -> dict:
    resp = requests.get(f"{CLOB_URL}/book", params={"token_id": token_id}, timeout=5)
    resp.raise_for_status()
    return resp.json()


def best_quotes(book: dict) -> Tuple[float, float]:
    """Return (best_bid, best_ask) from a CLOB book response. Missing
    sides default to the extremes (0.0 bid / 1.0 ask) so a one-sided book
    doesn't look artificially attractive."""
    bids = book.get("bids") or []
    asks = book.get("asks") or []
    best_bid = max((float(b["price"]) for b in bids), default=0.0)
    best_ask = min((float(a["price"]) for a in asks), default=1.0)
    return best_bid, best_ask
