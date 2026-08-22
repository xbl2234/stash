from polybot.pricing.volatility import EwmaVolEstimator


def test_first_update_returns_zero():
    est = EwmaVolEstimator(halflife_seconds=60)
    sigma = est.update(0.0, 100.0)
    assert sigma == 0.0


def test_flat_price_gives_zero_vol():
    est = EwmaVolEstimator(halflife_seconds=60)
    est.update(0.0, 100.0)
    sigma = est.update(10.0, 100.0)
    assert sigma == 0.0


def test_moving_price_gives_positive_vol():
    est = EwmaVolEstimator(halflife_seconds=60)
    est.update(0.0, 100.0)
    sigma = est.update(1.0, 101.0)
    assert sigma > 0.0


def test_rejects_nonpositive_price():
    est = EwmaVolEstimator(halflife_seconds=60)
    import pytest

    with pytest.raises(ValueError):
        est.update(0.0, -1.0)
