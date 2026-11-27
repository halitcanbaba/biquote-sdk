# Changelog

## 0.4.0 — 2026-11-27

**Demo trading.** Virtual margin accounts marked to the live feed: market,
limit and stop orders, stop loss and take profit, partial close, margin and
stop-out. No signup and no real money.

**Added**

- `createDemoAccount()` / `create_demo_account()` opens an account with the
  balance, leverage and stop-out level you choose and returns a `DemoAccount`.
  Its `key` is shown once and is the account; reopen it later with
  `demoAccount(key)` / `demo_account(key)`.
- `DemoAccount`: `summary`, `update`, `reset`, `delete`, `buy`, `sell`,
  `order`, `orders`, `modifyOrder`, `cancelOrder`, `positions`,
  `modifyPosition`, `close`, `closeAll`, `history`, `instrument` (snake_case
  in Python).
- `BiquoteError` now carries `code` and `detail` when the API sends them
  (`insufficient_margin`, `market_closed`, `invalid_volume` ...).
- JavaScript: errors are now `BiquoteError` (a subclass of `Error`, same
  message as before) with `status`, `path`, `code` and `detail`.

**Notes**

- Live account events (`ReceiveTrade`, `ReceiveAccount`) are on the SignalR
  hub via `SubscribeAccount(accountKey)`; these clients are REST only.
- Accounts are in USD, hedged, with no swap, commission or slippage. An
  account unused for 30 days is deleted.

## 0.3.0 — 2026-08-24

**A closed market is no longer an error.**

`tick()` and `latest()` now return the last known price when a market is shut,
instead of raising. Forex stops quoting from Friday night to Sunday night and
equities stop for most of every day; 97% of weekend requests to the underlying
endpoint used to fail.

**Changed**

- `marketState` (`"open"` | `"closed"`), `stale`, `quoteAgeSeconds` and
  `lastQuoteAt` are now on **every** tick response, live or not. In 0.2.0 they
  appeared only when you passed `allowStale`, which meant `if "stale" in tick`
  worked as a proxy for "I asked for stale data". **That check is no longer
  meaningful** — read `marketState` instead.
- `allow_stale` / `allowStale` now defaults to the server's setting rather than
  `False`. Pass it explicitly as `False` for the strict behaviour: an error as
  soon as a quote is over five minutes old, which is what a trading client
  wants.
- An error still means an unknown symbol, or one that has not quoted in over
  seven days — at that age it is a delisted instrument, not a closed market.

**Notes**

- The SignalR hub seeds a subscription with the last known quote and sends a
  `ReceiveSubscriptionState` message distinguishing `open` / `closed` /
  `unknown`. Previously a weekend subscriber received nothing at all, which was
  also what a misspelled symbol looked like.

## 0.2.0 — 2026-08-24

First release from this repository. `0.1.0` pointed its `repository` metadata
at a private repo, so the **Repository** link on npm and PyPI 404'd for
everyone who clicked it.

**Added**

- `allowStale` / `allow_stale` on `tick()` and `latest()`. Quotes expire five
  minutes after the last tick, which for forex means all weekend — the default
  still raises, so a trading client is never handed a stale price by accident,
  but a dashboard can now ask for the last known one. Responses carry `stale`
  and `quoteAgeSeconds`.
- `quotedWithinDays` / `quoted_within_days` on `symbols()`. `liveOnly` means
  "quoting this second" and empties out at the close; this is the filter for
  anything that has to stay stable across a weekend.
- `symbol(name)` — metadata for one instrument (description, type, exchange,
  digits, tick size, contract size).
- `active()` — symbols currently receiving ticks.
- `news(kind)` covering `market`, `crypto`, `technology`, `hn` and `search`.
  The first three mix in Hacker News stories; `hn` is Hacker News alone.

**Changed**

- TypeScript definitions cover the new fields and return real types where they
  previously said `unknown`.

**Notes**

- `ohlc(limit=N)` returns up to N+1 bars: the API includes the in-progress bar
  alongside the N closed ones.

## 0.1.0

Initial release on npm and PyPI.
