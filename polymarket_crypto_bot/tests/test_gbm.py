import math

from polybot.pricing.gbm import fair_probability_up, norm_cdf


def test_norm_cdf_symmetry():
    assert math.isclose(norm_cdf(0.0), 0.5, abs_tol=1e-9)
    assert math.isclose(norm_cdf(1.0) + norm_cdf(-1.0), 1.0, abs_tol=1e-9)


def test_fair_probability_at_the_money_is_near_half():
    p = fair_probability_up(open_price=100.0, current_price=100.0, sigma_annual=0.6, seconds_remaining=150)
    # the -0.5*variance drift term pulls it just below 0.5 at the money
    assert 0.45 < p < 0.5


def test_fair_probability_increases_with_current_price():
    p_low = fair_probability_up(100.0, 99.5, 0.6, 150)
    p_high = fair_probability_up(100.0, 100.5, 0.6, 150)
    assert p_low < p_high


def test_fair_probability_at_expiry_is_deterministic():
    assert fair_probability_up(100.0, 101.0, 0.6, 0) == 1.0
    assert fair_probability_up(100.0, 99.0, 0.6, 0) == 0.0


def test_zero_vol_is_deterministic():
    assert fair_probability_up(100.0, 101.0, 0.0, 100) == 1.0
    assert fair_probability_up(100.0, 99.0, 0.0, 100) == 0.0


def test_more_time_remaining_pulls_probability_toward_half():
    # same price move, but with more time left there's more chance to
    # reverse, so the probability should sit closer to 0.5
    p_soon = fair_probability_up(100.0, 100.5, 0.6, 30)
    p_later = fair_probability_up(100.0, 100.5, 0.6, 280)
    assert abs(p_later - 0.5) < abs(p_soon - 0.5)
