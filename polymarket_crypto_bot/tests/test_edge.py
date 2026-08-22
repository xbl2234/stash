from polybot.pricing.gbm import fair_probability_up
from polybot.strategy.edge import MarketQuote, evaluate_edge


def test_evaluate_edge_finds_yes_when_market_underprices_it():
    fair_up = fair_probability_up(100.0, 101.0, 0.6, 120)
    quote = MarketQuote(
        yes_bid=fair_up - 0.10, yes_ask=fair_up - 0.05,
        no_bid=(1 - fair_up) - 0.02, no_ask=(1 - fair_up) + 0.02,
    )
    result = evaluate_edge(100.0, 101.0, 0.6, 120, quote, min_edge=0.02)
    assert result.side == "YES"
    assert result.edge >= 0.02


def test_evaluate_edge_none_when_market_is_efficient():
    fair_up = fair_probability_up(100.0, 100.2, 0.6, 120)
    quote = MarketQuote(
        yes_bid=fair_up - 0.001, yes_ask=fair_up + 0.05,
        no_bid=(1 - fair_up) - 0.001, no_ask=(1 - fair_up) + 0.05,
    )
    result = evaluate_edge(100.0, 100.2, 0.6, 120, quote, min_edge=0.03)
    assert result.side == "NONE"
