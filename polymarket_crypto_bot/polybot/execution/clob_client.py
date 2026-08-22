"""Thin wrapper around py-clob-client for LIVE order placement on
Polymarket.

DANGER: this module places real orders with real money when
dry_run=False. It is intentionally kept separate from the strategy,
sizing, and backtest code so that nothing else in this project needs to
import it -- you can research, backtest, and paper-trade the strategy
indefinitely without ever loading this file.

To go live you must:
  1. `pip install py-clob-client`
  2. export POLYMARKET_PRIVATE_KEY=<your wallet's private key>
     (never commit this; keep it in your shell env or a secrets manager)
  3. optionally export POLYMARKET_FUNDER_ADDRESS if using a proxy wallet
  4. construct LiveClobClient(dry_run=False) explicitly

There is no default path in this codebase that flips dry_run to False on
its own -- that switch is a decision only you make.
"""

from __future__ import annotations

import os
from typing import Optional


class LiveClobClient:
    def __init__(
        self,
        dry_run: bool = True,
        host: str = "https://clob.polymarket.com",
        chain_id: int = 137,
    ):
        self.dry_run = dry_run
        self.host = host
        self.chain_id = chain_id
        self._client = None

    def _ensure_client(self):
        if self._client is not None:
            return self._client
        if self.dry_run:
            raise RuntimeError("refusing to build a live client while dry_run=True")
        try:
            from py_clob_client.client import ClobClient
        except ImportError as exc:
            raise RuntimeError(
                "py-clob-client is required for live trading: pip install py-clob-client"
            ) from exc

        private_key = os.environ.get("POLYMARKET_PRIVATE_KEY")
        if not private_key:
            raise RuntimeError(
                "set POLYMARKET_PRIVATE_KEY to trade live -- refusing to proceed without it"
            )
        funder: Optional[str] = os.environ.get("POLYMARKET_FUNDER_ADDRESS")
        client = ClobClient(self.host, key=private_key, chain_id=self.chain_id, funder=funder)
        client.set_api_creds(client.create_or_derive_api_creds())
        self._client = client
        return client

    def place_limit_order(self, token_id: str, side: str, price: float, size: float) -> dict:
        """side is "BUY" or "SELL". In dry_run mode, returns the order
        that *would* be sent instead of sending it."""
        if self.dry_run:
            return {
                "dry_run": True,
                "token_id": token_id,
                "side": side,
                "price": price,
                "size": size,
            }
        client = self._ensure_client()
        from py_clob_client.clob_types import OrderArgs

        order_args = OrderArgs(token_id=token_id, price=price, size=size, side=side)
        signed_order = client.create_order(order_args)
        return client.post_order(signed_order)
