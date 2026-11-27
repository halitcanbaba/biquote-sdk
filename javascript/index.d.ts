export interface BiquoteTick {
    symbol: string;
    description?: string | null;
    bid: number;
    ask: number;
    /** Midpoint of bid/ask — use this as the price. `last`/`volume` are always 0 on this feed. */
    mid: number;
    spread: number;
    last: number;
    volume: number;
    high: number;
    low: number;
    direction: "UP" | "DOWN" | "FLAT" | string;
    dayDiffPercent: number;
    timestamp: string;
    /** MetaTrader's native format. NOT reliably parseable by `new Date()` — parse `timestamp`. */
    time?: string;
    source: string;
    /** "open" while the symbol is quoting, "closed" once it has stopped. Always present. */
    marketState: "open" | "closed";
    /** True once the quote is over 5 minutes old. Always present. */
    stale: boolean;
    /** Seconds since the quote was taken. 0 while live. Always present. */
    quoteAgeSeconds: number;
    /** When the quote was taken. Always present. */
    lastQuoteAt: string;
}

export interface BiquoteBar {
    openTime: string;
    open: number;
    high: number;
    low: number;
    close: number;
    volume: number;
    tickVolume: number;
    isOpen: boolean;
}

export interface BiquoteSymbol {
    name: string;
    description: string;
    type: string;
    exchange: string;
    source: string;
    digits?: number;
    tickSize?: number;
    tickValue?: number;
    contractSize?: number;
    currency?: string;
    /** The broker lists this instrument. True for nearly everything. */
    isActive?: boolean;
    /** Ticks are flowing right now. False for FX and equities outside market hours. */
    hasData?: boolean;
}

export interface BiquoteNewsItem {
    title: string;
    description: string;
    url: string;
    publisher: string | null;
    publishedDate: string;
    imageUrl: string | null;
}

export type NewsKind = "market" | "crypto" | "technology" | "hn" | "search";

export interface BiquoteCalendarEvent {
    id: string;
    eventId: string;
    time: string;
    period?: string | null;
    countryCode: string;
    currency: string;
    name: string;
    importance: "none" | "low" | "medium" | "high";
    type: "event" | "indicator" | "holiday";
    unit?: string | null;
    multiplier?: string | null;
    actual?: number | null;
    forecast?: number | null;
    previous?: number | null;
    revisedPrevious?: number | null;
    timeMode: "exact" | "date" | "notime" | "tentative";
}

export interface OhlcOptions {
    interval?: "1m" | "5m" | "15m" | "30m" | "1h" | "4h" | "1d";
    limit?: number;
    from?: string;
    to?: string;
}

export declare class Biquote {
    constructor(opts?: { baseUrl?: string; apiKey?: string });
    tick(symbol: string, opts?: { allowStale?: boolean }): Promise<BiquoteTick>;
    latest(symbols: string[], opts?: { allowStale?: boolean }): Promise<Record<string, BiquoteTick>>;
    ohlc(symbol: string, opts?: OhlcOptions): Promise<BiquoteBar[]>;
    symbols(opts?: { liveOnly?: boolean; quotedWithinDays?: number; activeOnly?: boolean; type?: string; exchange?: string; source?: string }): Promise<BiquoteSymbol[]>;
    symbol(name: string): Promise<BiquoteSymbol>;
    search(q: string, opts?: { liveOnly?: boolean; limit?: number }): Promise<BiquoteSymbol[]>;
    active(): Promise<BiquoteSymbol[]>;
    gainers(opts?: { type?: string; exchange?: string; limit?: number; period?: string }): Promise<unknown>;
    losers(opts?: { type?: string; exchange?: string; limit?: number; period?: string }): Promise<unknown>;
    mostActive(opts?: { type?: string; exchange?: string; limit?: number }): Promise<unknown>;
    marketSummary(opts?: { type?: string; exchange?: string }): Promise<unknown>;
    calendar(opts?: { from?: string; to?: string; countries?: string; importance?: string; type?: string; limit?: number }): Promise<BiquoteCalendarEvent[]>;
    calendarUpcoming(opts?: { limit?: number; countries?: string; importance?: string }): Promise<BiquoteCalendarEvent[]>;
    calendarCountries(): Promise<unknown>;
    news(kind?: NewsKind, opts?: { q?: string; language?: string; country?: string; maxResults?: number }): Promise<BiquoteNewsItem[]>;
    /** Opens a virtual margin account. Store `account.key`: it is shown once and is the account. */
    createDemoAccount(opts?: DemoAccountSettings & { balance?: number }): Promise<DemoAccount>;
    /** Reopens a demo account from its key. Makes no request. */
    demoAccount(key: string): DemoAccount;
}

/** A non-2xx answer from the API. */
export declare class BiquoteError extends Error {
    status: number;
    path: string;
    /** The API's error code, when it sent one. Demo trading always does. */
    code?: DemoErrorCode | string;
    /** The API's own sentence about what went wrong. */
    detail?: string;
}

export type DemoErrorCode =
    | "unauthorized" | "not_found" | "invalid_request" | "unknown_symbol" | "invalid_volume"
    | "invalid_price" | "invalid_stops" | "market_closed" | "insufficient_margin"
    | "instrument_not_tradable" | "limit_reached" | "account_limit";

export interface DemoAccountSettings {
    /** 1 to 1000. Default 100. */
    leverage?: number;
    /** Margin level (%) under which positions are closed. 0 to 100. Default 50. */
    stopOutLevel?: number;
    /** Margin level (%) under which a margin_call event is sent. Default 100. */
    marginCallLevel?: number;
    name?: string;
}

export interface DemoAccountSummary {
    id: string;
    name: string | null;
    currency: string;
    balance: number;
    equity: number;
    margin: number;
    freeMargin: number;
    /** equity / margin x 100; null with nothing open. */
    marginLevel: number | null;
    floatingProfit: number;
    leverage: number;
    stopOutLevel: number;
    marginCallLevel: number;
    openPositions: number;
    pendingOrders: number;
    createdAt: string;
}

export type DemoSide = "buy" | "sell";

export interface DemoPosition {
    id: number;
    symbol: string;
    side: DemoSide;
    volume: number;
    openPrice: number;
    openTime: string;
    stopLoss: number | null;
    takeProfit: number | null;
    currentPrice: number | null;
    profit: number | null;
    margin: number | null;
    comment: string | null;
}

export interface DemoOrder {
    id: number;
    symbol: string;
    side: DemoSide;
    type: "limit" | "stop";
    volume: number;
    price: number;
    stopLoss: number | null;
    takeProfit: number | null;
    comment: string | null;
    createdAt: string;
}

export interface DemoDeal {
    id: number;
    positionId: number;
    symbol: string;
    side: DemoSide;
    volume: number;
    openPrice: number;
    openTime: string;
    closePrice: number;
    closeTime: string;
    profit: number;
    reason: "user" | "stop_loss" | "take_profit" | "stop_out" | "reset";
    comment: string | null;
}

export interface DemoInstrument {
    symbol: string;
    /** Units of the instrument in one lot. */
    contractSize: number;
    profitCurrency: string;
    minVolume: number;
    volumeStep: number;
    maxVolume: number;
    digits: number;
    /** Where the contract came from: the broker terminal, a hand-set value, or a default. */
    source: "broker" | "config" | "catalogue" | "default";
    tradable: boolean;
    leverage: number;
    /** Margin one lot needs on this account right now; null without a price. */
    marginPerLot: number | null;
}

export interface DemoOrderOptions {
    /** "market" (default), "limit" or "stop". The last two need `price`. */
    type?: "market" | "limit" | "stop";
    price?: number;
    stopLoss?: number;
    takeProfit?: number;
    comment?: string;
}

export interface DemoOrderResult {
    /** Set for a market order. */
    position: DemoPosition | null;
    /** Set for a limit or stop order. */
    order: DemoOrder | null;
    account: DemoAccountSummary;
}

export interface DemoCloseResult {
    deals: DemoDeal[];
    account: DemoAccountSummary;
}

export declare class DemoAccount {
    /** The secret that identifies the account. Shown once at creation. */
    readonly key: string;
    /** The account as it was when created; undefined for a reopened account. */
    readonly created?: DemoAccountSummary;
    summary(): Promise<DemoAccountSummary>;
    update(settings: DemoAccountSettings): Promise<DemoAccountSummary>;
    reset(opts?: { balance?: number }): Promise<DemoAccountSummary>;
    delete(): Promise<null>;
    order(order: DemoOrderOptions & { symbol: string; side: DemoSide; volume: number }): Promise<DemoOrderResult>;
    buy(symbol: string, volume: number, opts?: DemoOrderOptions): Promise<DemoOrderResult>;
    sell(symbol: string, volume: number, opts?: DemoOrderOptions): Promise<DemoOrderResult>;
    orders(): Promise<DemoOrder[]>;
    modifyOrder(id: number, changes: { price?: number; volume?: number; stopLoss?: number; takeProfit?: number }): Promise<DemoOrder>;
    cancelOrder(id: number): Promise<DemoOrder>;
    positions(): Promise<DemoPosition[]>;
    modifyPosition(id: number, stops?: { stopLoss?: number; takeProfit?: number }): Promise<DemoPosition>;
    close(id: number, opts?: { volume?: number }): Promise<DemoCloseResult>;
    closeAll(): Promise<DemoCloseResult>;
    history(opts?: { limit?: number; before?: number }): Promise<DemoDeal[]>;
    instrument(symbol: string): Promise<DemoInstrument>;
}

export default Biquote;
