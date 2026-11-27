# biquote

Free real-time market data for Python - forex, crypto, gold, index CFDs and a 54-country economic calendar, streamed from a MetaTrader 5 feed.

**No API key. No signup. 15,000 requests/min.**

```bash
pip install biquote
```

```python
from biquote import Biquote

bq = Biquote()

# One quote - use "mid" as the price
tick = bq.tick("EURUSD")
print(tick["mid"], tick["dayDiffPercent"])

# Up to 100 symbols in one request
ticks = bq.latest(["EURUSD", "XAUUSD", "BTCUSD", "USDTRY"])

# OHLC candles into pandas (oldest first)
import pandas as pd
df = pd.DataFrame(bq.ohlc("XAUUSD", interval="1h", limit=500))

# Only the ~280 instruments that are live right now
live = bq.symbols(live_only=True)

# This week's high-impact macro events
events = bq.calendar(importance="high", countries="US,EU,GB")
```

## Demo trading

Virtual margin accounts marked to the same live prices. No signup, no real money.

```python
acct = bq.create_demo_account(balance=10_000, leverage=100, stop_out_level=50)
print(acct.key)                            # shown once: store it, it is the account

opened = acct.buy("XAUUSD", 0.1, stop_loss=3500, take_profit=3800)
acct.sell("EURUSD", 0.5, type="limit", price=1.12)       # pending order

print(acct.summary())                      # balance, equity, margin, marginLevel
acct.close(opened["position"]["id"], volume=0.05)        # partial close
print(acct.history())

# later, from the stored key
same = bq.demo_account(os.environ["BIQUOTE_DEMO_KEY"])
```

A refused request raises `BiquoteError` with a `code` (`insufficient_margin`, `market_closed`, `invalid_volume` ...). Lot sizes come from the broker where known: check `acct.instrument("UKOIL")` before sizing a trade. Full rules: [docs](https://biquote.io/docs/#demo-trading).

## Good to know

- `last` and `volume` are always `0` on FX/CFD feeds - `mid` is the price.
- The catalogue lists ~1,700 instruments but only ~280 quote at any moment; filter with `symbols(live_only=True)`.
- For push updates use the SignalR hub at `https://biquote.io/hubs/tick` (no rate limit) - see the [API docs](https://biquote.io/docs/).
- Docs: https://biquote.io/docs/ - Widgets: https://widgets.biquote.io

MIT (c) biquote.io
