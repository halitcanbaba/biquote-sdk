"""A terminal watchlist that refreshes in place.

    python watchlist.py EURUSD XAUUSD BTCUSD USDTRY

Closed markets still show a price — the API returns the last one — so the rows
get labelled rather than passed off as live.

No API key needed:  pip install biquote
"""

import sys
import time

from biquote import Biquote, BiquoteError

REFRESH_SECONDS = 2
DEFAULT_SYMBOLS = ["EURUSD", "XAUUSD", "BTCUSD", "USDTRY"]


def digits_for(price: float) -> int:
    """Show precision that carries information, not trailing zeroes."""
    p = abs(price)
    if p >= 1000:
        return 2
    if p >= 10:
        return 3
    return 5


def render(rows: dict) -> None:
    print("\033[H\033[J", end="")  # home + clear
    print(f"{'SYMBOL':<10}{'PRICE':>14}{'CHANGE':>10}  {'STATUS':<8}DESCRIPTION")
    print("-" * 78)

    # ASCII only in anything printed: these run in cmd.exe as often as not,
    # and a Windows console at codepage 850 turns an em dash into mojibake.
    for symbol, tick in rows.items():
        if tick is None:
            print(f"{symbol:<10}{'-':>14}{'-':>10}  {'no data':<8}")
            continue

        price = tick["mid"] or (tick["bid"] + tick["ask"]) / 2
        stale = tick.get("marketState") == "closed"
        change = tick["dayDiffPercent"]

        # ANSI colour, but only for a live quote — a green +1.2% next to a
        # three-day-old price reads as movement that is not happening.
        if stale:
            change_text, colour = "closed", "\033[90m"
        else:
            change_text = f"{change:+.2f}%"
            colour = "\033[32m" if change >= 0 else "\033[31m"

        print(
            f"{symbol:<10}"
            f"{price:>14,.{digits_for(price)}f}"
            f"{colour}{change_text:>10}\033[0m"
            f"  {'stale' if stale else 'live':<8}"
            f"{tick.get('description') or ''}"
        )

    print(f"\nrefreshing every {REFRESH_SECONDS}s - ctrl-c to stop")


def main() -> int:
    symbols = [s.upper() for s in sys.argv[1:]] or DEFAULT_SYMBOLS
    bq = Biquote()

    try:
        while True:
            try:
                # One request for the whole list, not one per symbol.
                # Closed markets come back with their last price.
                ticks = bq.latest(symbols)
            except BiquoteError as err:
                print(f"api error: {err}", file=sys.stderr)
                time.sleep(REFRESH_SECONDS)
                continue

            render({s: ticks.get(s) for s in symbols})
            time.sleep(REFRESH_SECONDS)
    except KeyboardInterrupt:
        print()
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
