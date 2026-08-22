from polybot.backtest.engine import run_backtest


def _rising_series(n_windows: int = 5) -> list:
    series = []
    price = 100.0
    t = 0.0
    for _ in range(n_windows):
        for _ in range(30):
            series.append((t, price))
            price *= 1.0005
            t += 10.0
    series.append((t, price))
    return series


def test_backtest_against_efficient_market_finds_no_edge():
    # mm_lag_bias=0 means the synthetic market already prices the model's
    # own fair value (plus spread) -- no free lunch by construction.
    series = _rising_series()
    result = run_backtest(series, window_seconds=300, decision_interval_seconds=30, spread=0.02, mm_lag_bias=0.0)
    assert len(result.trades) == 0


def test_backtest_against_stale_market_finds_edge_and_trades():
    # a market maker lagging the model's view by 10c is a real edge to
    # exploit, so the strategy should find and take it.
    series = _rising_series()
    result = run_backtest(
        series, window_seconds=300, decision_interval_seconds=30,
        starting_bankroll=1000.0, spread=0.01, mm_lag_bias=-0.10,
    )
    assert len(result.trades) >= 1
    assert result.ending_bankroll > 0


def test_empty_series_returns_empty_result():
    result = run_backtest([], starting_bankroll=1000.0)
    assert result.trades == []
    assert result.ending_bankroll == 1000.0
