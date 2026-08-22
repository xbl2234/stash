"""Paper-trading broker: simulates fills against a quoted market. Places
no real orders -- safe to run continuously to validate the strategy's
edge before ever touching execution/clob_client.py."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class Fill:
    market_id: str
    side: str  # "YES" or "NO"
    price: float
    contracts: float
    timestamp: float


@dataclass
class Position:
    market_id: str
    side: str
    contracts: float
    entry_price: float


class PaperBroker:
    """Fills orders immediately at the quoted price (no partial fills or
    latency modeling); good enough to evaluate strategy edge net of the
    real bid/ask spread it was sized against.
    """

    def __init__(self, starting_bankroll: float):
        self.bankroll = starting_bankroll
        self.positions: Dict[str, Position] = {}
        self.fills: List[Fill] = []
        self.closed_pnl: List[float] = []

    def open_position(
        self, market_id: str, side: str, price: float, contracts: float, timestamp: float
    ) -> Fill:
        cost = price * contracts
        if cost > self.bankroll:
            raise ValueError(f"insufficient bankroll: need {cost:.2f}, have {self.bankroll:.2f}")
        self.bankroll -= cost
        self.positions[market_id] = Position(market_id, side, contracts, price)
        fill = Fill(market_id, side, price, contracts, timestamp)
        self.fills.append(fill)
        return fill

    def resolve_market(self, market_id: str, outcome_up: bool) -> float:
        """Settle a position when its market resolves. Returns realized PnL
        (0.0 if there was no open position for this market)."""
        pos = self.positions.pop(market_id, None)
        if pos is None:
            return 0.0
        won = (pos.side == "YES" and outcome_up) or (pos.side == "NO" and not outcome_up)
        payout = pos.contracts if won else 0.0
        cost = pos.entry_price * pos.contracts
        pnl = payout - cost
        self.bankroll += payout
        self.closed_pnl.append(pnl)
        return pnl
