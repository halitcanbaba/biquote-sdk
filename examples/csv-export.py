"""Export daily candles to CSV.

    python csv-export.py XAUUSD                 -> XAUUSD_1d.csv
    python csv-export.py EURUSD --interval 1h --limit 500

Intervals: 1m 5m 15m 30m 1h 4h 1d. History runs roughly a year deep on the
daily series; intraday series are shorter.

No API key needed:  pip install biquote
"""

import argparse
import csv
import sys

from biquote import Biquote, BiquoteError


def main() -> int:
    ap = argparse.ArgumentParser(description="Export biquote OHLC candles to CSV.")
    ap.add_argument("symbol", help="e.g. EURUSD, XAUUSD, BTCUSD")
    ap.add_argument("--interval", default="1d",
                    choices=["1m", "5m", "15m", "30m", "1h", "4h", "1d"])
    ap.add_argument("--limit", type=int, default=365, help="number of bars (default 365)")
    ap.add_argument("-o", "--out", help="output path (default <SYMBOL>_<interval>.csv)")
    args = ap.parse_args()

    symbol = args.symbol.upper()
    out = args.out or f"{symbol}_{args.interval}.csv"

    bq = Biquote()
    try:
        bars = bq.ohlc(symbol, interval=args.interval, limit=args.limit)
    except BiquoteError as err:
        print(f"error: {err}", file=sys.stderr)
        return 1

    if not bars:
        print(f"no {args.interval} history for {symbol}", file=sys.stderr)
        return 1

    # ohlc() returns oldest-first, which is what every charting and backtest
    # library expects. The raw endpoint sends newest-first; the client flips it.
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["time", "open", "high", "low", "close", "tick_volume"])
        for b in bars:
            w.writerow([
                b.get("openTime") or b.get("timestamp"),
                b["open"], b["high"], b["low"], b["close"],
                b.get("tickVolume", 0),
            ])

    first = bars[0].get("openTime", "?")
    last = bars[-1].get("openTime", "?")
    print(f"{len(bars)} bars -> {out}  ({first} .. {last})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
