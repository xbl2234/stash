# polybot — a statistically-edged bot for Polymarket's 5-minute crypto markets

Polymarket runs 5-minute "will BTC/ETH be up or down" markets: a market
opens at a strike price, and YES pays $1 if the reference price is
higher at close, NO pays $1 if it's lower. That's a binary (digital)
option. This bot prices that option itself, from the crypto's own
realized volatility, and only trades when the market's quote is
meaningfully off from that fair value.

**This is not financial advice, and it is not a guaranteed-profit
system.** The model's two assumptions — zero drift over 5 minutes, and
that recent realized vol predicts the next few minutes' vol — are
reasonable but not always true, and Polymarket's market makers may
already price short-dated crypto vol efficiently, in which case there's
no edge to find. Trade with money you can afford to lose, start in paper
mode, and validate on a backtest before ever considering live money.

## The math

For a driftless GBM `dS/S = σ dW`, the probability the price finishes
above today's open, given the current price and time remaining, is:

```
P(up) = Φ( (ln(S_t / S_0) - 0.5 σ² τ) / (σ √τ) )
```

— the same d2 term used to price a cash-or-nothing binary option, with
`σ` estimated from the crypto's own recent realized volatility (EWMA of
log returns) instead of an implied vol. See `polybot/pricing/gbm.py`.

**Edge** = model fair probability − market's ask price for that side.
Only trade when edge clears a minimum threshold that already accounts
for fees/spread (`polybot/strategy/edge.py`).

**Sizing** uses fractional Kelly (default 1/4 Kelly, hard-capped per
trade) so a mis-estimated edge can't blow up the bankroll
(`polybot/strategy/sizing.py`).

**Risk limits** (`polybot/risk/limits.py`) enforce a max daily loss, max
concurrent positions, and a max stake per market, checked before every
trade regardless of what the sizing model says.

## Architecture

```
polybot/
  pricing/     GBM fair-probability model + EWMA realized-vol estimator
  data/        Binance (underlying price) + Polymarket Gamma/CLOB (market data) — public, read-only
  strategy/    edge = fair value vs market quote; Kelly-based position sizing
  risk/        pre-trade risk checks (daily loss, exposure, per-trade cap)
  execution/
    paper_broker.py   simulated fills — safe, no real orders, default execution path
    clob_client.py    real order placement via py-clob-client — gated behind dry_run=False + your own wallet key
  backtest/    replay historical price data through the strategy, with a synthetic market-maker quote
  bot.py       ties data + model + sizing + risk together into a TradingBot
scripts/
  run_backtest.py   pulls Binance klines and backtests the strategy
  run_paper.py      skeleton for a live paper-trading loop (needs Polymarket market-schema verification — see the file)
```

## Setup

```bash
cd polymarket_crypto_bot
pip install -r requirements.txt
pytest tests/ -v
```

All the math (pricing, sizing, risk, paper broker, backtest engine) is
tested with no network calls required.

## Backtesting

```bash
python scripts/run_backtest.py BTCUSDT 1000 0.0    # efficient synthetic market -> expect ~0 trades
python scripts/run_backtest.py BTCUSDT 1000 -0.03  # market maker lagging fair value by 3c -> real edge to size
```

This pulls recent 1-minute Binance klines and replays them through
5-minute windows. There's no bundled historical Polymarket orderbook
data, so the "market" side is synthesized: a spread around a (possibly
lagged/biased) view of the model's own fair value. `mm_lag_bias=0`
should find ~0 trades — that's the correct sanity check, confirming the
strategy doesn't fabricate edge against a market that's already correct.
Nonzero bias tests how much of the edge survives real frictions if the
market actually is slow to react. **1-minute kline resolution is coarse
for a 5-minute strategy** — for a real edge estimate, feed the engine
tick data or recorded Polymarket quotes instead.

## Paper trading

`scripts/run_paper.py` wires `TradingBot` up to live Binance + Polymarket
data with `PaperBroker` (no real orders). Before running it unattended,
read the NOTE in that file: Polymarket's Gamma API market schema
(specifically, where to find the *open/strike* price for the current
5-minute window) needs to be verified against a live response, since
that field isn't guaranteed stable and the strike generally has to be
captured yourself the moment each window opens.

## Going live

Live trading is deliberately walled off in `polybot/execution/clob_client.py`
and requires you to explicitly construct `LiveClobClient(dry_run=False)`,
install `py-clob-client`, and set `POLYMARKET_PRIVATE_KEY` (your wallet's
key — never commit it) yourself. Nothing else in this codebase flips
that switch on its own. Swap `PaperBroker` for `LiveClobClient` in
`TradingBot` only once you've validated the edge on a backtest and in
paper mode over enough windows to trust the numbers, and start with
minimum size.
