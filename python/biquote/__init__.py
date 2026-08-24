"""biquote — free real-time market data client (https://biquote.io).

Forex, crypto, gold, index CFDs and a 54-country economic calendar from a
MetaTrader 5 feed. No API key required; anonymous quota is 15,000
requests/min per IP.

    from biquote import Biquote
    bq = Biquote()
    print(bq.tick("EURUSD")["mid"])
"""

from __future__ import annotations

from typing import Any, Iterable, Optional

import requests

__all__ = ["Biquote", "BiquoteError"]
__version__ = "0.3.0"

_DEFAULT_BASE = "https://biquote.io"


class BiquoteError(RuntimeError):
    """Raised when the API answers with a non-2xx status."""

    def __init__(self, status: int, path: str, body: str):
        super().__init__(f"biquote {status} {path}: {body[:200]}")
        self.status = status
        self.path = path


class Biquote:
    """Thin client over the biquote REST API. Every method returns parsed JSON."""

    def __init__(self, base_url: str = _DEFAULT_BASE, api_key: Optional[str] = None,
                 timeout: float = 10.0, session: Optional[requests.Session] = None):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._session = session or requests.Session()
        if api_key:  # optional — the API is open without one
            self._session.headers["X-API-Key"] = api_key

    def _get(self, path: str, params: Any = None) -> Any:
        r = self._session.get(self.base_url + path, params=params, timeout=self.timeout)
        if not r.ok:
            raise BiquoteError(r.status_code, path, r.text)
        return r.json()

    # ── ticks ────────────────────────────────────────────────────────
    def tick(self, symbol: str, allow_stale: Optional[bool] = None) -> dict:
        """Latest quote. Use ``mid`` as the price — ``last``/``volume`` are always 0.

        A closed market returns its last known price rather than raising, so
        check the state before showing a number as current::

            t = bq.tick("EURUSD")
            if t["marketState"] == "closed":
                show(t["mid"], "market closed")
            else:
                show(t["mid"], f"{t['dayDiffPercent']:+.2f}%")

        ``marketState`` (``"open"``/``"closed"``), ``stale`` and
        ``quoteAgeSeconds`` are on every response, live or not.

        Pass ``allow_stale=False`` for the strict behaviour — raises
        :class:`BiquoteError` as soon as a quote is over five minutes old,
        which is what a trading client wants. Either way it raises for an
        unknown symbol, or one that has not quoted in over seven days.
        """
        params = None if allow_stale is None else {"allowStale": str(allow_stale).lower()}
        return self._get(f"/api/{symbol.upper()}", params=params)

    def latest(self, symbols: Iterable[str], allow_stale: Optional[bool] = None) -> dict:
        """Latest quotes for up to 100 symbols in one request, keyed by symbol."""
        params = [("symbols", s.upper()) for s in symbols]
        if allow_stale is not None:
            params.append(("allowStale", str(allow_stale).lower()))
        return self._get("/api/latest", params=params)

    def ohlc(self, symbol: str, interval: str = "1h", limit: int = 100,
             from_: Optional[str] = None, to: Optional[str] = None) -> list:
        """OHLC bars, oldest first. Intervals: 1m 5m 15m 30m 1h 4h 1d."""
        params = {"interval": interval, "limit": limit}
        if from_:
            params["from"] = from_
        if to:
            params["to"] = to
        env = self._get(f"/api/{symbol.upper()}/ohlc", params=params)
        return list(reversed(env.get("bars", [])))  # API sends newest-first

    # ── symbols ──────────────────────────────────────────────────────
    def symbols(self, live_only: bool = False, quoted_within_days: Optional[int] = None,
                **filters: Any) -> list:
        """Symbol catalogue.

        ``live_only=True`` means "quoting this second", so it empties out for
        forex and equities the moment their market closes. For anything that
        has to stay stable across a weekend — a picker, a cached list — pass
        ``quoted_within_days=7`` instead.
        """
        params = dict(filters)
        if live_only:
            params["liveOnly"] = "true"
        if quoted_within_days is not None:
            params["quotedWithinDays"] = quoted_within_days
        return self._get("/api/symbols", params=params)

    def symbol(self, name: str) -> dict:
        """Metadata for one symbol: description, type, exchange, digits, tick size."""
        return self._get(f"/api/symbols/{name.upper()}")

    def search(self, q: str, live_only: bool = False, limit: int = 25) -> list:
        params = {"q": q, "limit": limit}
        if live_only:
            params["liveOnly"] = "true"
        return self._get("/api/symbols/search", params=params)

    def active(self) -> list:
        """Symbols currently receiving ticks, with description/type/exchange."""
        return self._get("/api/active")

    # ── market stats ─────────────────────────────────────────────────
    def gainers(self, **params: Any) -> dict:
        return self._get("/api/market/gainers", params=params)

    def losers(self, **params: Any) -> dict:
        return self._get("/api/market/losers", params=params)

    def most_active(self, **params: Any) -> dict:
        return self._get("/api/market/most-active", params=params)

    def market_summary(self, **params: Any) -> dict:
        return self._get("/api/market/summary", params=params)

    # ── economic calendar ────────────────────────────────────────────
    def calendar(self, **params: Any) -> list:
        """Events in a date range. Filters: from, to, countries, importance, type, limit."""
        return self._get("/api/calendar", params=params)

    def calendar_upcoming(self, **params: Any) -> list:
        return self._get("/api/calendar/upcoming", params=params)

    def calendar_countries(self) -> list:
        return self._get("/api/calendar/countries")

    # ── news ─────────────────────────────────────────────────────────
    def news(self, kind: str = "market", **params: Any) -> list:
        """News. ``kind`` is market | crypto | technology | hn | search.

        The market, crypto and technology feeds mix in Hacker News stories;
        ``hn`` is Hacker News alone. ``search`` takes ``q``.
        """
        if kind == "search":
            return self._get("/api/news/search", params=params)
        return self._get(f"/api/news/{kind}", params=params)
