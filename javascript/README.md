# biquote

Free real-time market data for Node and the browser — forex, crypto, gold, index CFDs and a 54-country economic calendar, streamed from a MetaTrader 5 feed.

**No API key. No signup. 15,000 requests/min.** Zero dependencies (uses global `fetch`).

```bash
npm install biquote
```

```js
import Biquote from "biquote";
const bq = new Biquote();

// One quote — use `mid` as the price
const eurusd = await bq.tick("EURUSD");
console.log(eurusd.mid, eurusd.dayDiffPercent);

// Up to 100 symbols in one request
const ticks = await bq.latest(["EURUSD", "XAUUSD", "BTCUSD", "USDTRY"]);

// OHLC candles (oldest first)
const bars = await bq.ohlc("XAUUSD", { interval: "1h", limit: 500 });

// Only the ~280 instruments that are live right now
const live = await bq.symbols({ liveOnly: true });

// This week's high-impact macro events
const events = await bq.calendar({ importance: "high", countries: "US,EU,GB" });
```

## Demo trading

Virtual margin accounts marked to the same live prices. No signup, no real money.

```js
const acct = await bq.createDemoAccount({ balance: 10000, leverage: 100, stopOutLevel: 50 });
console.log(acct.key);                     // shown once: store it, it is the account

const { position } = await acct.buy("XAUUSD", 0.1, { stopLoss: 3000, takeProfit: 4500 });
await acct.sell("EURUSD", 0.5, { type: "limit", price: 1.12 });   // pending order

console.log(await acct.summary());         // balance, equity, margin, marginLevel
await acct.close(position.id, { volume: 0.05 });                  // partial close
console.log(await acct.history());

// later, from the stored key
const same = bq.demoAccount(process.env.BIQUOTE_DEMO_KEY);
```

A refused request throws `BiquoteError` with a `code` (`insufficient_margin`, `market_closed`, `invalid_volume` ...). Lot sizes come from the broker where known: check `acct.instrument("UKOIL")` before sizing a trade. Full rules: [docs](https://biquote.io/docs/#demo-trading).

## Streaming

For push updates skip polling entirely — the SignalR hub at
`https://biquote.io/hubs/tick` has no rate limit. See the
[API docs](https://biquote.io/docs/) for a full example.

## Good to know

- `last` and `volume` are always `0` on FX/CFD feeds — `mid` is the price.
- The catalogue lists ~1,700 instruments but only ~280 quote at any moment; filter with `symbols({ liveOnly: true })`.
- CORS is open — this client works directly in the browser too.
- Docs: <https://biquote.io/docs/> · Widgets: <https://widgets.biquote.io> · llms.txt: <https://biquote.io/llms.txt>

MIT © biquote.io
