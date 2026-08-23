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

## Good to know

- `last` and `volume` are always `0` on FX/CFD feeds - `mid` is the price.
- The catalogue lists ~1,700 instruments but only ~280 quote at any moment; filter with `symbols(live_only=True)`.
- For push updates use the SignalR hub at `https://biquote.io/hubs/tick` (no rate limit) - see the [API docs](https://biquote.io/docs/).
- Docs: https://biquote.io/docs/ - Widgets: https://widgets.biquote.io

MIT (c) biquote.io
