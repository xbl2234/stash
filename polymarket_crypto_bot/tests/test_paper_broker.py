import pytest

from polybot.execution.paper_broker import PaperBroker


def test_open_and_win():
    broker = PaperBroker(starting_bankroll=100.0)
    broker.open_position("m1", "YES", price=0.5, contracts=10, timestamp=0.0)
    assert broker.bankroll == 95.0
    pnl = broker.resolve_market("m1", outcome_up=True)
    assert pnl == 5.0
    # bankroll = 95 after paying for the position + 10 payout on the win
    assert broker.bankroll == 105.0


def test_open_and_lose():
    broker = PaperBroker(starting_bankroll=100.0)
    broker.open_position("m1", "NO", price=0.4, contracts=10, timestamp=0.0)
    pnl = broker.resolve_market("m1", outcome_up=True)
    assert pnl == -4.0
    assert broker.bankroll == 96.0


def test_insufficient_bankroll_raises():
    broker = PaperBroker(starting_bankroll=1.0)
    with pytest.raises(ValueError):
        broker.open_position("m1", "YES", price=0.5, contracts=10, timestamp=0.0)


def test_resolving_unknown_market_is_a_noop():
    broker = PaperBroker(starting_bankroll=100.0)
    assert broker.resolve_market("nope", outcome_up=True) == 0.0
