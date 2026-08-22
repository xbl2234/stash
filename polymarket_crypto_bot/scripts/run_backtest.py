#!/usr/bin/env python3
"""Fetch recent Binance klines and backtest the GBM-edge strategy against
a synthetic market-maker quote.

Usage:
    python scripts/run_backtest.py [SYMBOL] [KLINE_LIMIT] [MM_LAG_BIAS]

MM_LAG_BIAS defaults to 0.0, i.e. an *efficient* synthetic market that
already prices in the model's fair value -- expect ~0 trades in that
case, which is the correct sanity check (no free lunch by construction).
Pass a small nonzero bias (e.g. -0.03) to see how the strategy performs
against a market that's slightly slow to react, which is the actual bet
this strategy is making about real order books.
"""

import sys

sys.path.insert(0, __file__.rsplit("/scripts/", 1)[0])

from polybot.backtest.engine import run_backtest  # noqa: E402
from polybot.backtest.metrics import max_drawdown, sharpe_like  # noqa: E402
from polybot.data import binance_feed  # noqa: E402


def main() -> None:
    symbol = sys.argv[1] if len(sys.argv) > 1 else "BTCUSDT"
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 1000
    mm_lag_bias = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0
    starting_bankroll = 1000.0

    print(f"fetching {limit} 1m klines for {symbol} from Binance...")
    klines = binance_feed.get_recent_klines(symbol, interval="1m", limit=limit)

    result = run_backtest(
        klines,
        starting_bankroll=starting_bankroll,
        mm_lag_bias=mm_lag_bias,
    )

    print(f"symbol={symbol} bars={len(klines)} mm_lag_bias={mm_lag_bias} trades={len(result.trades)}")
    print(f"total_pnl={result.total_pnl:.2f} ending_bankroll={result.ending_bankroll:.2f}")
    print(f"win_rate={result.win_rate:.2%}")
    pnls = [t.pnl for t in result.trades]
    print(f"sharpe_like={sharpe_like(pnls):.3f} max_drawdown={max_drawdown(pnls, starting_bankroll):.2%}")


if __name__ == "__main__":
    main()
