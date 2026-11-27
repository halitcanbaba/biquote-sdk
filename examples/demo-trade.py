"""Open a demo account, buy gold with a stop and a target, watch it, close it.

    pip install biquote
    python demo-trade.py

Virtual money on live prices. Nothing here can place a real trade.
"""

import time

from biquote import Biquote, BiquoteError

bq = Biquote()
acct = bq.create_demo_account(balance=10_000, leverage=100, stop_out_level=50)
print("account key (keep it to come back to this account):", acct.key)

spec = acct.instrument("XAUUSD")
print(f"1 lot = {spec['contractSize']:g} oz, margin per lot {spec['marginPerLot']:.2f} USD")

try:
    price = bq.tick("XAUUSD", allow_stale=False)["mid"]
    opened = acct.buy("XAUUSD", 0.1, stop_loss=round(price - 20, 2), take_profit=round(price + 20, 2))
except BiquoteError as e:
    # market_closed on a weekend, insufficient_margin if the size is too big ...
    raise SystemExit(f"order refused: {e.code}: {e.detail}")

position = opened["position"]
print(f"bought 0.1 lot at {position['openPrice']}")

for _ in range(5):
    time.sleep(2)
    s = acct.summary()
    print(f"equity {s['equity']:.2f}  margin {s['margin']:.2f}  level {s['marginLevel']}%")

if acct.positions():          # still open: neither the stop nor the target was hit
    acct.close(position["id"])
for deal in acct.history():
    print(f"closed at {deal['closePrice']} ({deal['reason']}): {deal['profit']:+.2f} USD")

acct.delete()
