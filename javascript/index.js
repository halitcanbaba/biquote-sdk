// biquote — free real-time market data client (https://biquote.io)
// Zero dependencies; uses global fetch (Node 18+ and every browser).
// No API key required. Anonymous quota: 15,000 requests/min per IP.

const DEFAULT_BASE = "https://biquote.io";

/**
 * A non-2xx answer from the API. `status` is the HTTP status; `code` is the
 * API's own error code when it sent one (the demo trading endpoints always
 * do: "insufficient_margin", "market_closed", "invalid_volume", ...).
 */
export class BiquoteError extends Error {
    constructor(status, path, body) {
        let parsed = null;
        try { parsed = JSON.parse(body); } catch { /* not JSON */ }
        super(`biquote ${status} ${path}: ${String(body).slice(0, 200)}`);
        this.name = "BiquoteError";
        this.status = status;
        this.path = path;
        this.code = parsed && typeof parsed.code === "string" ? parsed.code : undefined;
        this.detail = parsed && typeof parsed.message === "string" ? parsed.message : undefined;
    }
}

export class Biquote {
    /** @param {{ baseUrl?: string, apiKey?: string }} [opts] */
    constructor(opts = {}) {
        this.baseUrl = (opts.baseUrl ?? DEFAULT_BASE).replace(/\/$/, "");
        this.apiKey = opts.apiKey; // optional — the API is open without one
    }

    /**
     * One HTTP call. Throws {@link BiquoteError} for a non-2xx answer;
     * returns parsed JSON, or null when the answer has no body (204).
     * @private
     */
    async _request(method, path, { params, body, headers } = {}) {
        const url = new URL(this.baseUrl + path);
        for (const [k, v] of Object.entries(params ?? {})) {
            if (v === undefined || v === null) continue;
            if (Array.isArray(v)) for (const item of v) url.searchParams.append(k, String(item));
            else url.searchParams.set(k, String(v));
        }
        const h = { ...(this.apiKey ? { "X-API-Key": this.apiKey } : {}), ...(headers ?? {}) };
        const init = { method, headers: h };
        if (body !== undefined) {
            h["Content-Type"] = "application/json";
            init.body = JSON.stringify(body);
        }
        const res = await fetch(url, init);
        const text = await res.text().catch(() => "");
        if (!res.ok) throw new BiquoteError(res.status, path, text);
        return text ? JSON.parse(text) : null;
    }

    #get(path, params) { return this._request("GET", path, { params }); }

    /**
     * Latest quote for one symbol. Use `mid` as the price — `last`/`volume`
     * are always 0 on a CFD feed.
     *
     * When the market is closed you get the last known price, not an error.
     * Every response carries `marketState` ("open" | "closed"), `stale` and
     * `quoteAgeSeconds`, so check one before showing a number as current:
     *
     *     const t = await bq.tick("EURUSD");
     *     if (t.marketState === "closed") show(t.mid, "market closed");
     *     else                            show(t.mid, `${t.dayDiffPercent}%`);
     *
     * Pass `{ allowStale: false }` for the strict behaviour — throws as soon
     * as a quote is over five minutes old, which is what a trading client
     * wants. Either way it throws for an unknown symbol, or one that has not
     * quoted in over seven days.
     */
    tick(symbol, { allowStale } = {}) {
        return this.#get(`/api/${encodeURIComponent(symbol.toUpperCase())}`, { allowStale });
    }

    /** Latest quotes for up to 100 symbols in one request, keyed by symbol. */
    latest(symbols, { allowStale } = {}) {
        return this.#get("/api/latest", { symbols: symbols.map(s => s.toUpperCase()), allowStale });
    }

    /** OHLC bars. Returns the bars array (oldest first). Intervals: 1m 5m 15m 30m 1h 4h 1d. */
    async ohlc(symbol, { interval = "1h", limit = 100, from, to } = {}) {
        const env = await this.#get(`/api/${encodeURIComponent(symbol.toUpperCase())}/ohlc`,
            { interval, limit, from, to });
        return (env.bars ?? []).slice().reverse(); // API sends newest-first
    }

    /**
     * Symbol catalogue.
     *
     * `liveOnly` means "quoting this second", so it empties out for FX and
     * equities the moment their market closes. For anything that has to stay
     * stable — a picker, a nav menu, a cached list — use
     * `quotedWithinDays: 7` instead.
     */
    symbols({ liveOnly, quotedWithinDays, activeOnly, type, exchange, source } = {}) {
        return this.#get("/api/symbols", { liveOnly, quotedWithinDays, activeOnly, type, exchange, source });
    }

    /** Metadata for one symbol: description, type, exchange, digits, tick size. */
    symbol(name) { return this.#get(`/api/symbols/${encodeURIComponent(name.toUpperCase())}`); }

    /** Search symbols by name or description. */
    search(q, { liveOnly, limit } = {}) { return this.#get("/api/symbols/search", { q, liveOnly, limit }); }

    /** Symbols currently receiving ticks, with description/type/exchange. */
    active() { return this.#get("/api/active"); }

    /** Top gainers / losers (period: 1H 4H 1D 1W) and today's biggest movers. */
    gainers(opts = {}) { return this.#get("/api/market/gainers", opts); }
    losers(opts = {}) { return this.#get("/api/market/losers", opts); }
    mostActive(opts = {}) { return this.#get("/api/market/most-active", opts); }
    marketSummary(opts = {}) { return this.#get("/api/market/summary", opts); }

    /** Economic calendar — 54 countries, actual/forecast/previous. */
    calendar(opts = {}) { return this.#get("/api/calendar", opts); }
    calendarUpcoming(opts = {}) { return this.#get("/api/calendar/upcoming", opts); }
    calendarCountries() { return this.#get("/api/calendar/countries"); }

    /**
     * News. `kind` is one of market | crypto | technology | hn, or pass
     * `{ q }` to search. The market, crypto and technology feeds mix in
     * Hacker News stories; `hn` is Hacker News alone.
     */
    news(kind = "market", opts = {}) {
        if (kind === "search") return this.#get("/api/news/search", opts);
        return this.#get(`/api/news/${encodeURIComponent(kind)}`, opts);
    }

    // ── demo trading ─────────────────────────────────────────────────

    /**
     * Opens a virtual margin account marked to the live feed. No signup and
     * no real money. Every setting is optional:
     *
     *     const acct = await bq.createDemoAccount({ balance: 10000, leverage: 100, stopOutLevel: 50 });
     *     console.log(acct.key);            // shown once — store it, it IS the account
     *     await acct.buy("XAUUSD", 0.1, { stopLoss: 3000, takeProfit: 4500 });
     *
     * Defaults: balance 10,000 USD, leverage 1:100, stop-out at 50% margin
     * level, margin call at 100%. At most 20 accounts per IP per day.
     *
     * @param {{ balance?: number, leverage?: number, stopOutLevel?: number, marginCallLevel?: number, name?: string }} [opts]
     * @returns {Promise<DemoAccount>}
     */
    async createDemoAccount(opts = {}) {
        const created = await this._request("POST", "/api/demo/accounts", { body: opts });
        return new DemoAccount(this, created.accountKey, created.account);
    }

    /** Reopens a demo account from the key `createDemoAccount` gave you. Makes no request. */
    demoAccount(key) { return new DemoAccount(this, key); }
}

/**
 * A demo trading account. Get one from `createDemoAccount()` or
 * `demoAccount(key)`. A refused request throws {@link BiquoteError} with a
 * `code` such as "insufficient_margin" or "market_closed".
 */
export class DemoAccount {
    /** @private */
    constructor(client, key, created) {
        if (!key) throw new Error("A demo account key is required");
        this.client = client;
        /** The secret that identifies the account. Shown once at creation. */
        this.key = key;
        /** The account as it was when created; undefined for a reopened account. */
        this.created = created;
    }

    #call(method, path, opts = {}) {
        return this.client._request(method, `/api/demo${path}`, { ...opts, headers: { "X-Demo-Key": this.key } });
    }

    /** Balance, equity, margin, free margin and margin level right now. */
    summary() { return this.#call("GET", "/account"); }

    /** Change leverage, stopOutLevel, marginCallLevel or name. Refused if it would cause a stop-out. */
    update(settings) { return this.#call("PATCH", "/account", { body: settings }); }

    /** Closes everything, clears the history and restores the balance (or sets a new one). */
    reset({ balance } = {}) { return this.#call("POST", "/account/reset", { body: { balance } }); }

    /** Deletes the account for good. */
    delete() { return this.#call("DELETE", "/account"); }

    /**
     * Places an order. `type` is "market" (default), "limit" or "stop"; the
     * last two need `price`. A market order answers with `position`, a
     * pending one with `order`; both carry the updated `account`.
     */
    order({ symbol, side, volume, type, price, stopLoss, takeProfit, comment }) {
        return this.#call("POST", "/orders", {
            body: { symbol: String(symbol).toUpperCase(), side, volume, type, price, stopLoss, takeProfit, comment },
        });
    }

    /** Buy at market, or pass `{ type: "limit" | "stop", price }` for a pending order. */
    buy(symbol, volume, opts = {}) { return this.order({ ...opts, symbol, volume, side: "buy" }); }

    /** Sell at market, or pass `{ type: "limit" | "stop", price }` for a pending order. */
    sell(symbol, volume, opts = {}) { return this.order({ ...opts, symbol, volume, side: "sell" }); }

    /** Pending orders. */
    orders() { return this.#call("GET", "/orders"); }

    /**
     * Changes a pending order. `price` and `volume` keep their value when
     * left out; `stopLoss` and `takeProfit` are replaced, so leave one out to clear it.
     */
    modifyOrder(id, changes) { return this.#call("PATCH", `/orders/${id}`, { body: changes }); }

    cancelOrder(id) { return this.#call("DELETE", `/orders/${id}`); }

    /** Open positions with current price, floating profit and margin. */
    positions() { return this.#call("GET", "/positions"); }

    /** Sets stop loss and take profit. Both are replaced; leave one out to clear it. */
    modifyPosition(id, { stopLoss, takeProfit } = {}) {
        return this.#call("PATCH", `/positions/${id}`, { body: { stopLoss, takeProfit } });
    }

    /** Closes a position, or part of it when `volume` is given. */
    close(id, { volume } = {}) { return this.#call("POST", `/positions/${id}/close`, { body: { volume } }); }

    /** Closes every position whose market is open. */
    closeAll() { return this.#call("POST", "/positions/close-all"); }

    /** Closed trades, newest first. Page with `before` = the last id you received. */
    history({ limit, before } = {}) { return this.#call("GET", "/history", { params: { limit, before } }); }

    /**
     * The contract a symbol trades on: lot size, profit currency, volume
     * limits and the margin one lot needs on this account. Check it before
     * sizing a trade.
     */
    instrument(symbol) { return this.#call("GET", `/instruments/${encodeURIComponent(String(symbol).toUpperCase())}`); }
}

export default Biquote;
