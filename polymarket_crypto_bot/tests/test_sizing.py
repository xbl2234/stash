import math

from polybot.strategy.sizing import kelly_fraction, size_position


def test_kelly_zero_at_breakeven():
    assert math.isclose(kelly_fraction(0.5, 0.5), 0.0, abs_tol=1e-9)


def test_kelly_positive_with_edge():
    assert kelly_fraction(0.6, 0.5) > 0


def test_kelly_negative_edge_clamped_to_zero():
    assert kelly_fraction(0.4, 0.5) == 0.0


def test_kelly_degenerate_price_returns_zero():
    assert kelly_fraction(0.9, 0.0) == 0.0
    assert kelly_fraction(0.9, 1.0) == 0.0


def test_size_position_respects_hard_cap():
    result = size_position(win_prob=0.9, price=0.3, bankroll=1000, kelly_multiplier=1.0, max_fraction_per_trade=0.05)
    assert result.stake_fraction <= 0.05
    assert math.isclose(result.stake_amount, 0.05 * 1000, rel_tol=1e-6)


def test_size_position_scales_with_bankroll():
    small = size_position(0.6, 0.4, bankroll=100, kelly_multiplier=0.25, max_fraction_per_trade=0.5)
    large = size_position(0.6, 0.4, bankroll=1000, kelly_multiplier=0.25, max_fraction_per_trade=0.5)
    assert math.isclose(large.stake_amount, small.stake_amount * 10, rel_tol=1e-6)
