"""Pre-trade risk checks: the last line of defense against a bad edge
estimate or a stale price feed turning into outsized losses."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Tuple


@dataclass
class RiskLimits:
    max_position_per_market: float = 50.0
    max_open_positions: int = 5
    max_daily_loss: float = 100.0
    min_edge: float = 0.02


@dataclass
class RiskState:
    open_positions: int = 0
    realized_pnl_today: float = 0.0
    today: date = field(default_factory=date.today)


class RiskManager:
    def __init__(self, limits: RiskLimits):
        self.limits = limits
        self.state = RiskState()

    def _roll_day(self) -> None:
        today = date.today()
        if today != self.state.today:
            self.state.today = today
            self.state.realized_pnl_today = 0.0

    def can_trade(self, stake_amount: float) -> Tuple[bool, str]:
        self._roll_day()
        if self.state.realized_pnl_today <= -abs(self.limits.max_daily_loss):
            return False, "daily loss limit reached"
        if self.state.open_positions >= self.limits.max_open_positions:
            return False, "max open positions reached"
        if stake_amount > self.limits.max_position_per_market:
            return False, "stake exceeds per-market cap"
        if stake_amount <= 0:
            return False, "non-positive stake"
        return True, "ok"

    def record_open(self) -> None:
        self.state.open_positions += 1

    def record_close(self, pnl: float) -> None:
        self.state.open_positions = max(0, self.state.open_positions - 1)
        self._roll_day()
        self.state.realized_pnl_today += pnl
