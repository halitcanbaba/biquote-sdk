"""biquote — free real-time market data client (https://biquote.io).

Forex, crypto, gold, index CFDs and a 54-country economic calendar from a
MetaTrader 5 feed. No API key required; anonymous quota is 15,000
requests/min per IP.

    from biquote import Biquote
    bq = Biquote()
    print(bq.tick("EURUSD")["mid"])
"""

from __future__ import annotations

import json
from typing import Any, Iterable, Optional

import requests

__all__ = ["Biquote", "BiquoteError", "DemoAccount"]
__version__ = "0.4.0"

_DEFAULT_BASE = "https://biquote.io"


class BiquoteError(RuntimeError):
    """Raised when the API answers with a non-2xx status.

    ``status`` is the HTTP status. ``code`` is the API's own error code when
    it sent one (the demo trading endpoints always do: ``insufficient_margin``,
    ``market_closed``, ``invalid_volume`` ...) and ``detail`` its sentence
    about what went wrong; both are ``None`` otherwise.
    """

    def __init__(self, status: int, path: str, body: str):
        super().__init__(f"biquote {status} {path}: {body[:200]}")
        self.status = status
        self.path = path
        self.code: Optional[str] = None
        self.detail: Optional[str] = None
        try:
            parsed = json.loads(body)
        except ValueError:
            parsed = None
        if isinstance(parsed, dict):
            if isinstance(parsed.get("code"), str):
                self.code = parsed["code"]
            if isinstance(parsed.get("message"), str):
                self.detail = parsed["message"]


class Biquote:
    """Thin client over the biquote REST API. Every method returns parsed JSON."""

    def __init__(self, base_url: str = _DEFAULT_BASE, api_key: Optional[str] = None,
                 timeout: float = 10.0, session: Optional[requests.Session] = None):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._session = session or requests.Session()
        if api_key:  # optional — the API is open without one
            self._session.headers["X-API-Key"] = api_key

    def _request(self, method: str, path: str, params: Any = None, body: Any = None,
                 headers: Optional[dict] = None) -> Any:
        """One HTTP call. Returns parsed JSON, or None for an empty answer (204)."""
        r = self._session.request(method, self.base_url + path, params=params, json=body,
                                  headers=headers, timeout=self.timeout)
        if not r.ok:
            raise BiquoteError(r.status_code, path, r.text)
        return r.json() if r.content else None

    def _get(self, path: str, params: Any = None) -> Any:
        return self._request("GET", path, params=params)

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

    # ── demo trading ─────────────────────────────────────────────────
    def create_demo_account(self, balance: Optional[float] = None, leverage: Optional[int] = None,
                            stop_out_level: Optional[float] = None,
                            margin_call_level: Optional[float] = None,
                            name: Optional[str] = None) -> "DemoAccount":
        """Open a virtual margin account marked to the live feed.

        No signup and no real money. Every setting is optional::

            acct = bq.create_demo_account(balance=10_000, leverage=100, stop_out_level=50)
            print(acct.key)          # shown once - store it, it IS the account
            acct.buy("XAUUSD", 0.1, stop_loss=3000, take_profit=4500)

        Defaults: balance 10,000 USD, leverage 1:100, stop-out at 50% margin
        level, margin call at 100%. At most 20 accounts per IP per day.
        """
        body = _drop_none({"balance": balance, "leverage": leverage, "stopOutLevel": stop_out_level,
                           "marginCallLevel": margin_call_level, "name": name})
        created = self._request("POST", "/api/demo/accounts", body=body)
        return DemoAccount(self, created["accountKey"], created["account"])

    def demo_account(self, key: str) -> "DemoAccount":
        """Reopen a demo account from the key ``create_demo_account`` gave you. Makes no request."""
        return DemoAccount(self, key)


def _drop_none(d: dict) -> dict:
    return {k: v for k, v in d.items() if v is not None}


class DemoAccount:
    """A demo trading account.

    Get one from :meth:`Biquote.create_demo_account` or
    :meth:`Biquote.demo_account`. A refused request raises
    :class:`BiquoteError` with a ``code`` such as ``insufficient_margin`` or
    ``market_closed``.
    """

    def __init__(self, client: Biquote, key: str, created: Optional[dict] = None):
        if not key:
            raise ValueError("A demo account key is required")
        self._client = client
        #: The secret that identifies the account. Shown once at creation.
        self.key = key
        #: The account as it was when created; None for a reopened account.
        self.created = created

    def _call(self, method: str, path: str, params: Any = None, body: Any = None) -> Any:
        return self._client._request(method, "/api/demo" + path, params=params, body=body,
                                     headers={"X-Demo-Key": self.key})

    # ── account ──────────────────────────────────────────────────────
    def summary(self) -> dict:
        """Balance, equity, margin, free margin and margin level right now."""
        return self._call("GET", "/account")

    def update(self, leverage: Optional[int] = None, stop_out_level: Optional[float] = None,
               margin_call_level: Optional[float] = None, name: Optional[str] = None) -> dict:
        """Change settings. Refused if the change would cause a stop-out."""
        return self._call("PATCH", "/account", body=_drop_none({
            "leverage": leverage, "stopOutLevel": stop_out_level,
            "marginCallLevel": margin_call_level, "name": name}))

    def reset(self, balance: Optional[float] = None) -> dict:
        """Close everything, clear the history and restore the balance (or set a new one)."""
        return self._call("POST", "/account/reset", body=_drop_none({"balance": balance}))

    def delete(self) -> None:
        """Delete the account for good."""
        self._call("DELETE", "/account")

    # ── orders ───────────────────────────────────────────────────────
    def order(self, symbol: str, side: str, volume: float, type: Optional[str] = None,
              price: Optional[float] = None, stop_loss: Optional[float] = None,
              take_profit: Optional[float] = None, comment: Optional[str] = None) -> dict:
        """Place an order.

        ``type`` is ``"market"`` (default), ``"limit"`` or ``"stop"``; the
        last two need ``price``. A market order answers with ``position``, a
        pending one with ``order``; both carry the updated ``account``.
        """
        return self._call("POST", "/orders", body=_drop_none({
            "symbol": symbol.upper(), "side": side, "volume": volume, "type": type, "price": price,
            "stopLoss": stop_loss, "takeProfit": take_profit, "comment": comment}))

    def buy(self, symbol: str, volume: float, **kwargs: Any) -> dict:
        """Buy at market, or pass ``type="limit"``/``"stop"`` with ``price`` for a pending order."""
        return self.order(symbol, "buy", volume, **kwargs)

    def sell(self, symbol: str, volume: float, **kwargs: Any) -> dict:
        """Sell at market, or pass ``type="limit"``/``"stop"`` with ``price`` for a pending order."""
        return self.order(symbol, "sell", volume, **kwargs)

    def orders(self) -> list:
        """Pending orders."""
        return self._call("GET", "/orders")

    def modify_order(self, order_id: int, price: Optional[float] = None, volume: Optional[float] = None,
                     stop_loss: Optional[float] = None, take_profit: Optional[float] = None) -> dict:
        """Change a pending order.

        ``price`` and ``volume`` keep their value when left out; ``stop_loss``
        and ``take_profit`` are replaced, so leave one out to clear it.
        """
        return self._call("PATCH", f"/orders/{order_id}", body=_drop_none({
            "price": price, "volume": volume, "stopLoss": stop_loss, "takeProfit": take_profit}))

    def cancel_order(self, order_id: int) -> dict:
        return self._call("DELETE", f"/orders/{order_id}")

    # ── positions ────────────────────────────────────────────────────
    def positions(self) -> list:
        """Open positions with current price, floating profit and margin."""
        return self._call("GET", "/positions")

    def modify_position(self, position_id: int, stop_loss: Optional[float] = None,
                        take_profit: Optional[float] = None) -> dict:
        """Set stop loss and take profit. Both are replaced; leave one out to clear it."""
        return self._call("PATCH", f"/positions/{position_id}", body=_drop_none({
            "stopLoss": stop_loss, "takeProfit": take_profit}))

    def close(self, position_id: int, volume: Optional[float] = None) -> dict:
        """Close a position, or part of it when ``volume`` is given."""
        return self._call("POST", f"/positions/{position_id}/close", body=_drop_none({"volume": volume}))

    def close_all(self) -> dict:
        """Close every position whose market is open."""
        return self._call("POST", "/positions/close-all")

    def history(self, limit: int = 100, before: Optional[int] = None) -> list:
        """Closed trades, newest first. Page with ``before`` = the last id you received."""
        return self._call("GET", "/history", params=_drop_none({"limit": limit, "before": before}))

    def instrument(self, symbol: str) -> dict:
        """The contract a symbol trades on.

        Lot size, profit currency, volume limits and the margin one lot needs
        on this account. Check it before sizing a trade.
        """
        return self._call("GET", f"/instruments/{symbol.upper()}")
