from polybot.risk.limits import RiskLimits, RiskManager


def test_blocks_when_daily_loss_limit_hit():
    rm = RiskManager(RiskLimits(max_daily_loss=50))
    rm.record_open()
    rm.record_close(-60)
    ok, reason = rm.can_trade(10)
    assert not ok
    assert "daily loss" in reason


def test_blocks_when_max_open_positions_hit():
    rm = RiskManager(RiskLimits(max_open_positions=1))
    rm.record_open()
    ok, reason = rm.can_trade(1)
    assert not ok
    assert "open positions" in reason


def test_blocks_when_stake_exceeds_per_market_cap():
    rm = RiskManager(RiskLimits(max_position_per_market=10))
    ok, reason = rm.can_trade(20)
    assert not ok
    assert "per-market cap" in reason


def test_allows_reasonable_trade():
    rm = RiskManager(RiskLimits())
    ok, reason = rm.can_trade(5)
    assert ok
    assert reason == "ok"
