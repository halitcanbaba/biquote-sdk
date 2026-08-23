# Changelog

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
