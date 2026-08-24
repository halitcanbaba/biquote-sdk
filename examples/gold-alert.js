// Watch gold and fire once when it crosses a level.
//
//   node gold-alert.js 4600 above
//   node gold-alert.js 4400 below
//   node gold-alert.js 4600 above --symbol XAGUSD --interval 5
//
// Polling, so it has zero dependencies beyond the client. For a genuine
// stream, connect a SignalR client to https://biquote.io/hubs/tick and invoke
// Subscribe — that is pushed, unmetered, and does not count against the
// request limit. See https://biquote.io/docs/#websocket.
//
// No API key needed:  npm install biquote

import Biquote from "biquote";

function parseArgs(argv) {
    const [levelArg, directionArg] = argv;
    const level = Number(levelArg);
    const direction = (directionArg ?? "above").toLowerCase();

    if (!Number.isFinite(level) || !["above", "below"].includes(direction)) {
        console.error("usage: node gold-alert.js <level> <above|below> [--symbol XAUUSD] [--interval 10]");
        process.exit(2);
    }

    const flag = (name, fallback) => {
        const i = argv.indexOf(`--${name}`);
        return i !== -1 && argv[i + 1] ? argv[i + 1] : fallback;
    };

    return {
        level,
        direction,
        symbol: flag("symbol", "XAUUSD").toUpperCase(),
        intervalMs: Number(flag("interval", "10")) * 1000,
    };
}

const { level, direction, symbol, intervalMs } = parseArgs(process.argv.slice(2));
const bq = new Biquote();

// ASCII only in anything printed: these run in cmd.exe as often as not, and
// a Windows console at codepage 850 turns an em dash into mojibake.
console.log(`watching ${symbol} for a cross ${direction} ${level} - polling every ${intervalMs / 1000}s`);

// Arm only once we have seen the price on the other side of the level.
// Starting armed would fire immediately whenever the market is already past
// it, which is a notification about nothing.
let armed = false;

const crossed = price => (direction === "above" ? price >= level : price <= level);

async function poll() {
    let tick;
    try {
        // A closed market returns its last price, which is what lets this keep
        // watching over a weekend instead of erroring every poll.
        tick = await bq.tick(symbol);
    } catch (err) {
        console.error(`[${new Date().toISOString()}] ${err.message}`);
        return;
    }

    const price = tick.mid || (tick.bid + tick.ask) / 2;

    if (tick.marketState === "closed") {
        // Market shut. Say so once rather than every ten seconds.
        if (!poll.warnedStale) {
            const hours = Math.round(tick.quoteAgeSeconds / 3600);
            console.log(`${symbol} market closed - last price ${price} (${hours}h ago). Still watching.`);
            poll.warnedStale = true;
        }
        return;
    }
    poll.warnedStale = false;

    if (!armed) {
        if (!crossed(price)) {
            armed = true;
            console.log(`armed at ${price}`);
        }
        return;
    }

    if (crossed(price)) {
        console.log(`\n*** ${symbol} crossed ${direction} ${level} - now ${price} at ${tick.timestamp} ***\n`);
        process.exit(0);
    }
}

await poll();
setInterval(poll, intervalMs);
