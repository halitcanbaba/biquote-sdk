# biquote SDKs

Official JavaScript and Python clients for the [biquote](https://biquote.io)
market data API — real-time forex, gold, crypto and index CFD prices, OHLC
candles, and a 54-country economic calendar.

**No API key. No signup. 15,000 requests per minute per IP.**

```bash
npm install biquote      # Node 18+ / browsers
pip install biquote      # Python 3.9+
```

```js
import Biquote from "biquote";

const bq = new Biquote();
const eur = await bq.tick("EURUSD");
console.log(eur.mid, eur.dayDiffPercent);
```

```python
from biquote import Biquote

bq = Biquote()
eur = bq.tick("EURUSD")
print(eur["mid"], eur["dayDiffPercent"])
```

Both clients are thin wrappers over plain HTTP — you can skip them entirely:

```bash
curl https://biquote.io/api/EURUSD
curl "https://biquote.io/api/latest?symbols=EURUSD&symbols=XAUUSD"
curl "https://biquote.io/api/XAUUSD/ohlc?interval=1h&limit=100"
```

---

## What's in the feed

| | |
|---|---|
| Forex | ~160 pairs — majors, crosses and exotics including TRY, ZAR, MXN, THB |
| Metals & energy | Gold, silver, platinum, palladium, copper, Brent, WTI, natural gas |
| Crypto | BTC, ETH, XRP, SOL, BNB, LTC, BCH and crosses against JPY, AUD, ZAR, THB |
| Equities & indices | ~110 US, UK, HK and AU names as CFDs, plus DXY and the major index CFDs |
| Economic calendar | 54 countries, with actual / forecast / previous |
| History | OHLC from 1 minute to 1 day, roughly a year deep |

Source is a MetaTrader 5 broker feed. Read the next section before you build
on it.

## Two things that will bite you otherwise

**`last` and `volume` are always `0`.** This is CFD pricing, not exchange
data — there is no consolidated tape, so there is no last-traded price and no
real volume. Use `mid` (or `bid`/`ask`). Every client method that returns a
tick says so in its docstring, and it is the single most common mistake people
make with this API.

**Quotes expire when the market closes.** `tick()` raises after five minutes
without a tick, which for forex means all weekend and for equities means most
of the day. That is deliberate: a trading client should never be handed a
stale price silently. When you want the last known quote anyway — a dashboard,
a landing page — ask for it explicitly:

```python
eur = bq.tick("EURUSD", allow_stale=True)
if eur["stale"]:
    print("market closed, last price", eur["mid"], "age", eur["quoteAgeSeconds"], "s")
```

The same applies to the symbol list. `live_only=True` means "quoting this
second" and empties out over a weekend; use `quoted_within_days=7` for
anything that has to stay stable.

## Real-time streaming

The REST endpoints are for snapshots. For a live stream, connect a
[SignalR](https://learn.microsoft.com/aspnet/core/signalr/) client to
`https://biquote.io/hubs/tick` and invoke `Subscribe`:

```js
const conn = new signalR.HubConnectionBuilder()
  .withUrl("https://biquote.io/hubs/tick")
  .build();
conn.on("ReceiveTick", t => console.log(t.symbol, t.mid));
await conn.start();
await conn.invoke("Subscribe", "EURUSD");
```

Streaming is unmetered — it does not count against the request limit.

## Examples

- [`examples/watchlist.py`](examples/watchlist.py) — a terminal watchlist that
  refreshes in place and labels closed markets
- [`examples/csv-export.py`](examples/csv-export.py) — dump a year of daily
  candles to CSV
- [`examples/gold-alert.js`](examples/gold-alert.js) — stream gold and fire
  when it crosses a level

## Reference

- [API documentation](https://biquote.io/docs/) — every endpoint, the tick
  schema, rate limits, the SignalR contract
- [Swagger UI](https://biquote.io/swagger) — try requests in the browser
- [llms.txt](https://biquote.io/llms.txt) — the same, for coding agents
- [Live market pages](https://biquote.io/forex) — a page per instrument, with
  a chart, daily history and the API calls for that ticker
- [Embeddable widgets](https://widgets.biquote.io) — twelve widgets, one
  script tag

## Limits and honesty

Anonymous callers get 15,000 requests per minute per IP; over that the API
answers `429` with `Retry-After`. Batch with
`/api/latest?symbols=A&symbols=B` (a repeated parameter — a comma-separated
list does **not** work) and use the WebSocket for anything live.

What this is not: exchange-licensed data. There is no last-traded price, no
real volume, no order book depth, no fundamentals, and no decades of history.
If you are backtesting US equities over twenty years or need official NASDAQ
prints, you want a different provider. If you need live FX, metals and crypto
at real request volumes without a credit card, this is what it is for.

## Licence

MIT. See [LICENSE](LICENSE).
