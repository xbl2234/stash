"""Compute the statistical edge between model fair value and market price."""

from __future__ import annotations

from dataclasses import dataclass

from polybot.pricing.gbm import fair_probability_up


@dataclass
class MarketQuote:
    yes_bid: float
    yes_ask: float
    no_bid: float
    no_ask: float


@dataclass
class EdgeResult:
    fair_prob_up: float
    side: str  # "YES", "NO", or "NONE"
    entry_price: float
    edge: float  # best side's (fair value - cost) per $1 notional


def evaluate_edge(
    open_price: float,
    current_price: float,
    sigma_annual: float,
    seconds_remaining: float,
    quote: MarketQuote,
    min_edge: float = 0.02,
) -> EdgeResult:
    """Compare the GBM fair probability to the best available market price.

    Buying YES at yes_ask costs yes_ask and pays $1 if price finishes up;
    its edge is fair_prob_up - yes_ask. Buying NO at no_ask costs no_ask
    and pays $1 if price finishes down; its edge is (1 - fair_prob_up) -
    no_ask. Only the better side is returned, and only if it clears
    min_edge (which should already account for expected fees/slippage).
    """
    fair_up = fair_probability_up(open_price, current_price, sigma_annual, seconds_remaining)
    fair_down = 1.0 - fair_up

    edge_yes = fair_up - quote.yes_ask
    edge_no = fair_down - quote.no_ask

    if edge_yes >= edge_no and edge_yes >= min_edge:
        return EdgeResult(fair_up, "YES", quote.yes_ask, edge_yes)
    if edge_no > edge_yes and edge_no >= min_edge:
        return EdgeResult(fair_up, "NO", quote.no_ask, edge_no)
    return EdgeResult(fair_up, "NONE", 0.0, max(edge_yes, edge_no))
