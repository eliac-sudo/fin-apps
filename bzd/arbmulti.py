"""Price gaps across many exchanges and DEXes (asked by the user on 16 Dec 2026): coins, tokenized stocks and tokenized gold.

Every minute it reads each exchange's whole public ticker in one call (no keys), turns every price into USD, and for each asset
finds the cheapest place to buy and the dearest place to sell after both taker fees. Every 5 minutes it also asks two DEX
aggregators for executable quotes of 5,000 USD (Jupiter on Solana, ParaSwap on Ethereum, gas included).

Three kinds of rows:
    gap        buy on one venue, sell on another, after fees. Korea's exchanges are left out: capital controls keep their
               premium open for weeks, so it is shown apart.
    corea      the Korean price (Upbit, Bithumb, in KRW at the real rate) against the median of the others
    token      a tokenized stock (xStocks ...X, Ondo ...ON) or tokenized gold (PAXG, XAUT) against the real thing:
               the share on Yahoo while its market is open; gold against the front gold future, which usually sits a little above

Guards: a book thinner than 1,000 USD on top, or with under 250,000 USD of daily volume, is skipped; a venue more than 25% from
the others' median is set aside as probably a different token with the same name. A gap must hold on two reads to alert. A gap
that lasts for hours is usually a wallet closed for deposits or withdrawals, so nobody can close it.

It records, it does not trade. Rows go to data/arbitraggio/multi/; big held gaps go to Telegram once per pair every 6 hours.

    python -m bzd.arbmulti once        one read, printed
    python -m bzd.arbmulti riepilogo  how often and how long the gaps of the last 7 days lasted
"""
import json
import os
import statistics
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .recorder import BASE

UA = {"User-Agent": "Mozilla/5.0"}
FEES = {"binance": .001, "bybit": .001, "okx": .001, "kucoin": .001, "gate": .002, "mexc": .0005, "bitget": .001, "htx": .002,
        "bitfinex": .002, "cryptocom": .001, "bitstamp": .004, "kraken": .004, "coinbase": .006, "upbit": .0005, "bithumb": .0004,
        "jupiter": 0.0, "paraswap": 0.0}  # taker, entry tier; DEX quotes already include the pool fee
NAMES = {"binance": "Binance", "bybit": "Bybit", "okx": "OKX", "kucoin": "KuCoin", "gate": "Gate", "mexc": "MEXC", "bitget": "Bitget",
         "htx": "HTX", "bitfinex": "Bitfinex", "cryptocom": "Crypto.com", "bitstamp": "Bitstamp", "kraken": "Kraken", "coinbase": "Coinbase",
         "upbit": "Upbit", "bithumb": "Bithumb", "jupiter": "Jupiter (DEX Solana)", "paraswap": "ParaSwap (DEX Ethereum)"}
KOREA = ("upbit", "bithumb")
DEX = ("jupiter", "paraswap")
COINS = ("BTC ETH SOL XRP BNB DOGE ADA TRX AVAX LINK DOT TON SUI LTC BCH XLM HBAR UNI AAVE NEAR APT ARB OP PEPE SHIB ATOM ETC FIL "
         "INJ SEI TIA WLD ONDO ENA HYPE PAXG XAUT TAO RENDER JUP BONK WIF POL ALGO ICP KAS").split()
ALIAS = {"XBT": "BTC", "XXBT": "BTC", "XDG": "DOGE", "XXDG": "DOGE", "XETH": "ETH", "XXRP": "XRP", "XLTC": "LTC", "XXLM": "XLM", "XETC": "ETC",
         "MATIC": "POL", "UST": "USDT", "TESTAPI": None}
STOCKS = {"AAPL", "TSLA", "NVDA", "MSFT", "AMZN", "GOOGL", "META", "SPY", "QQQ", "COIN", "MSTR", "HOOD", "PLTR", "AMD", "CRCL", "NFLX",
          "GLD", "TLT", "AVGO", "ORCL", "IBM", "INTC", "JPM", "V", "MA", "LLY", "UNH", "XOM", "CVX", "KO", "PEP", "MCD", "DIS", "BABA",
          "TQQQ", "IWM", "VTI", "SLV", "CRWD", "ABNB", "UBER", "SHOP", "SQ", "PYPL"}
GOLD = ("PAXG", "XAUT")
MIN_DEPTH, MIN_VOL, OUTLIER, MAX_SPREAD = 1_000, 250_000, .25, .02
ALERT = {"cex": .01, "dex": .015}
LOG_FROM = .005
COOLDOWN = 6 * 3600
DEX_EVERY = 300
DEX_USD = 5_000


def get(url, timeout=20, data=None, headers=None):
    req = urllib.request.Request(url, data=json.dumps(data).encode() if data is not None else None, headers={**UA, **(headers or {}), **({"Content-Type": "application/json"} if data is not None else {})})
    return json.loads(urllib.request.urlopen(req, timeout=timeout).read())


def folder():
    f = Path(os.environ.get("BZD_DATA", BASE / "data")) / "arbitraggio" / "multi"
    f.mkdir(parents=True, exist_ok=True)
    return f


def canon(base):
    """The asset a venue's base symbol stands for: a coin in COINS, a tokenized stock ('AAPL·x', 'AAPL·on'), gold, or None."""
    if not base:
        return None
    b = base.upper().replace("-", "").replace("_", "")
    b = ALIAS.get(b, b)
    if b is None:
        return None
    if b in COINS:
        return b
    if b.endswith("X") and b[:-1] in STOCKS:
        return b[:-1] + "·x"
    if b.endswith("ON") and b[:-2] in STOCKS:
        return b[:-2] + "·on"
    return None


def split(sym, quotes=("USDT", "USDC", "USD", "KRW")):
    """('BTC', 'USDT') from 'BTCUSDT' when the venue glues the two."""
    s = sym.upper()
    for q in quotes:
        if s.endswith(q) and len(s) > len(q):
            return s[:-len(q)], q
    return None, None


def row(base, quote, bid, ask, bq=None, aq=None, vol=None):
    """One book: (asset, quote, bid, ask, top size in quote units or None, daily volume in quote units or None)."""
    a = canon(base)
    if not a or quote not in ("USD", "USDT", "USDC", "KRW"):
        return None
    try:
        bid, ask = float(bid), float(ask)
    except (TypeError, ValueError):
        return None
    if bid <= 0 or ask <= 0 or ask < bid * .5:
        return None
    depth = min(bid * float(bq), ask * float(aq)) if bq not in (None, "") and aq not in (None, "") else None
    return (a, quote, bid, ask, depth, float(vol) if vol not in (None, "") else None)


# ---- one parser per venue: the whole spot ticker in one call
def p_binance(d):
    return [row(*split(x["symbol"]), x["bidPrice"], x["askPrice"], x["bidQty"], x["askQty"]) for x in d]


def p_bybit(d):
    return [row(*split(x["symbol"]), x["bid1Price"], x["ask1Price"], x.get("bid1Size"), x.get("ask1Size"), x.get("turnover24h")) for x in d["result"]["list"]]


def p_okx(d):
    return [row(*x["instId"].split("-", 1), x["bidPx"], x["askPx"], x.get("bidSz"), x.get("askSz"), x.get("volCcy24h")) for x in d["data"] if x["instId"].count("-") == 1]


def p_kucoin(d):
    return [row(*x["symbol"].split("-", 1), x["buy"], x["sell"], x.get("bestBidSize"), x.get("bestAskSize"), x.get("volValue")) for x in d["data"]["ticker"] if x["symbol"].count("-") == 1]


def p_gate(d):
    return [row(*x["currency_pair"].split("_", 1), x["highest_bid"], x["lowest_ask"], vol=x.get("quote_volume")) for x in d if x["currency_pair"].count("_") == 1]


def p_mexc(d):
    return [row(*split(x["symbol"]), x["bidPrice"], x["askPrice"], x["bidQty"], x["askQty"]) for x in d]


def p_bitget(d):
    return [row(*split(x["symbol"]), x["bidPr"], x["askPr"], x.get("bidSz"), x.get("askSz"), x.get("quoteVolume")) for x in d["data"]]


def p_htx(d):
    return [row(*split(x["symbol"]), x["bid"], x["ask"], x.get("bidSize"), x.get("askSize"), x.get("vol")) for x in d["data"]]


def p_bitfinex(d):
    out = []
    for x in d:
        if not x[0].startswith("t") or len(x) < 11:
            continue
        s = x[0][1:]
        base, quote = s.split(":") if ":" in s else (s[:-3], s[-3:])
        quote = {"UST": "USDT", "UDC": "USDC"}.get(quote, quote)
        out.append(row(base, quote, x[1], x[3], x[2], x[4], x[8] * x[7] if x[7] and x[8] else None))
    return out


def p_cryptocom(d):
    return [row(*x["i"].split("_", 1), x.get("b"), x.get("k"), vol=x.get("vv")) for x in d["result"]["data"] if x["i"].count("_") == 1 and "PERP" not in x["i"]]


def p_bitstamp(d):
    return [row(*x["pair"].split("/", 1), x["bid"], x["ask"], vol=float(x["volume"]) * float(x["last"]) if x.get("volume") and x.get("last") else None)
            for x in d if x.get("pair", "").count("/") == 1 and x.get("market_type", "SPOT") == "SPOT"]


_KRAKEN = {"at": 0, "names": {}}


def p_kraken(d):
    if time.time() - _KRAKEN["at"] > 3600 or not _KRAKEN["names"]:
        pairs = get("https://api.kraken.com/0/public/AssetPairs")["result"]
        _KRAKEN["names"] = {k: v.get("wsname", "") for k, v in pairs.items()}
        _KRAKEN["at"] = time.time()
    out = []
    for k, t in d["result"].items():
        ws = _KRAKEN["names"].get(k, "")
        if ws.count("/") != 1:
            continue
        base, quote = ws.split("/")
        out.append(row(base, quote, t["b"][0], t["a"][0], t["b"][2], t["a"][2], float(t["v"][1]) * float(t["p"][1])))
    return out


def p_bithumb(d):
    out = []
    for coin, x in d["data"].items():
        if isinstance(x, dict) and x.get("bids") and x.get("asks"):
            b, a = x["bids"][0], x["asks"][0]
            out.append(row(coin, "KRW", b["price"], a["price"], b["quantity"], a["quantity"]))
    return out


_UPBIT = {"at": 0, "markets": []}


def read_upbit():
    if time.time() - _UPBIT["at"] > 3600 or not _UPBIT["markets"]:
        _UPBIT["markets"] = [m["market"] for m in get("https://api.upbit.com/v1/market/all") if m["market"].startswith("KRW-") and canon(m["market"][4:])]
        _UPBIT["at"] = time.time()
    out = []
    for x in get("https://api.upbit.com/v1/orderbook?markets=" + ",".join(_UPBIT["markets"])):
        u = x["orderbook_units"][0]
        out.append(row(x["market"][4:], "KRW", u["bid_price"], u["ask_price"], u["bid_size"], u["ask_size"]))
    return out


def read_coinbase():
    """Coinbase has no bulk book: only the biggest coins, one call each."""
    out = []
    for c in ("BTC", "ETH", "SOL", "XRP", "DOGE", "ADA", "LINK", "AVAX", "LTC", "SUI"):
        try:
            t = get(f"https://api.exchange.coinbase.com/products/{c}-USD/ticker", 10)
            out.append(row(c, "USD", t["bid"], t["ask"], vol=float(t["volume"]) * float(t["price"])))
        except Exception:  # noqa: BLE001
            pass
    return out


VENUES = {
    "binance": ("https://api.binance.com/api/v3/ticker/bookTicker", p_binance),
    "bybit": ("https://api.bybit.com/v5/market/tickers?category=spot", p_bybit),
    "okx": ("https://www.okx.com/api/v5/market/tickers?instType=SPOT", p_okx),
    "kucoin": ("https://api.kucoin.com/api/v1/market/allTickers", p_kucoin),
    "gate": ("https://api.gateio.ws/api/v4/spot/tickers", p_gate),
    "mexc": ("https://api.mexc.com/api/v3/ticker/bookTicker", p_mexc),
    "bitget": ("https://api.bitget.com/api/v2/spot/market/tickers", p_bitget),
    "htx": ("https://api.huobi.pro/market/tickers", p_htx),
    "bitfinex": ("https://api-pub.bitfinex.com/v2/tickers?symbols=ALL", p_bitfinex),
    "cryptocom": ("https://api.crypto.com/exchange/v1/public/get-tickers", p_cryptocom),
    "bitstamp": ("https://www.bitstamp.net/api/v2/ticker/", p_bitstamp),
    "kraken": ("https://api.kraken.com/0/public/Ticker", p_kraken),
    "bithumb": ("https://api.bithumb.com/public/orderbook/ALL_KRW?count=1", p_bithumb),
    "upbit": (None, read_upbit),
    "coinbase": (None, read_coinbase),
}


def read_venue(name):
    url, fn = VENUES[name]
    rows = fn() if url is None else fn(get(url))
    return [r for r in rows if r]


# ---- DEX: executable quotes, gas included
USDC_SOL = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"
SOL_MINT = "So11111111111111111111111111111111111111112"
EVM = {  # Ethereum mainnet: (address, decimals)
    "USDC": ("0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48", 6), "ETH": ("0xEeeeeEeeeEeEeeEeEeEeeEEEeeeeEeeeeeeeEEeE", 18),
    "BTC": ("0x2260FAC5E5542a773Aa44fBCfeDf7C193bc2C599", 8), "PAXG": ("0x45804880De22913dAFE09f4980848ECE6EcbAf78", 18),
    "XAUT": ("0x68749665FF8D2d112Fa859AA293F07A622782F38", 6), "LINK": ("0x514910771AF9Ca656af840dff83E8264EcF986CA", 18),
    "UNI": ("0x1f9840a85d5aF5bf1D1762F925BDADdC4201F984", 18), "AAVE": ("0x7Fc66500c84A76Ad7e9c93437bFc5Ac33E2DDaE9", 18),
    "ONDO": ("0xfAbA6f8e4a5E8Ab82F62fe7C39859FA577269BE3", 18),
}
_JUP = {"at": 0, "mints": {}}


def jupiter_mints():
    """SOL and the verified xStocks on Solana (Jupiter's own tags), refreshed once a day; unverified look-alikes are left out."""
    if time.time() - _JUP["at"] < 86400 and _JUP["mints"]:
        return _JUP["mints"]
    mints = {"SOL": (SOL_MINT, 9)}
    for stem in sorted(STOCKS):
        try:
            for t in get(f"https://lite-api.jup.ag/tokens/v2/search?query={stem}x", 10):
                tags = t.get("tags") or []
                if t.get("symbol", "").upper() == stem + "X" and t.get("isVerified") and "xstocks" in tags:
                    mints[stem + "·x"] = (t["id"], int(t.get("decimals") or 8))
                    break
        except Exception:  # noqa: BLE001
            pass
        time.sleep(.3)
    _JUP["mints"], _JUP["at"] = mints, time.time()
    return mints


def jupiter_quote(mint, dec):
    """(bid, ask) in USD for DEX_USD worth, from two Jupiter quotes (buy with USDC, then sell the same amount back)."""
    q = get(f"https://lite-api.jup.ag/swap/v1/quote?inputMint={USDC_SOL}&outputMint={mint}&amount={DEX_USD * 10**6}&slippageBps=50", 15)
    units = int(q["outAmount"])
    ask = DEX_USD / (units / 10**dec)
    q2 = get(f"https://lite-api.jup.ag/swap/v1/quote?inputMint={mint}&outputMint={USDC_SOL}&amount={units}&slippageBps=50", 15)
    bid = int(q2["outAmount"]) / 10**6 / (units / 10**dec)
    return bid, ask


def paraswap_quote(sym):
    addr, dec = EVM[sym]
    usdc, udec = EVM["USDC"]
    q = get(f"https://api.paraswap.io/prices?srcToken={usdc}&destToken={addr}&amount={DEX_USD * 10**udec}&srcDecimals={udec}&destDecimals={dec}&network=1&side=SELL", 15)["priceRoute"]
    units = int(q["destAmount"]) / 10**dec
    gas = float(q.get("gasCostUSD") or 0)
    ask = (DEX_USD + gas) / units
    q2 = get(f"https://api.paraswap.io/prices?srcToken={addr}&destToken={usdc}&amount={int(units * 10**dec)}&srcDecimals={dec}&destDecimals={udec}&network=1&side=SELL", 15)["priceRoute"]
    bid = (int(q2["destAmount"]) / 10**udec - float(q2.get("gasCostUSD") or 0)) / units
    return bid, ask


_DEX = {"at": 0, "rows": {}, "errors": {}}


def read_dex(now=None):
    """DEX books every DEX_EVERY seconds; between reads the last ones are reused (marked with their age)."""
    now = now or time.time()
    if now - _DEX["at"] < DEX_EVERY:
        return _DEX["rows"]
    rows, errors = {"jupiter": [], "paraswap": []}, {}
    try:
        for a, (mint, dec) in jupiter_mints().items():
            try:
                b, k = jupiter_quote(mint, dec)
                rows["jupiter"].append((a, "USD", b, k, DEX_USD, None))
            except Exception as e:  # noqa: BLE001
                errors[f"jupiter {a}"] = type(e).__name__
            time.sleep(.25)
    except Exception as e:  # noqa: BLE001
        errors["jupiter"] = type(e).__name__
    for sym in EVM:
        if sym == "USDC":
            continue
        try:
            b, k = paraswap_quote(sym)
            rows["paraswap"].append((sym, "USD", b, k, DEX_USD, None))
        except Exception as e:  # noqa: BLE001
            errors[f"paraswap {sym}"] = type(e).__name__
        time.sleep(.5)
    _DEX.update(at=now, rows=rows, errors=errors)
    return rows


# ---- reference prices: stablecoins, KRW, stocks, gold
_REF = {"at": 0, "krw": None, "stocks": {}, "gold": None}


def yahoo_spark(symbols):
    """{symbol: meta} for up to 20 symbols in one Yahoo call."""
    out = {}
    for k in range(0, len(symbols), 20):
        part = ",".join(urllib.parse.quote(x) for x in symbols[k:k + 20])
        for x in get(f"https://query1.finance.yahoo.com/v7/finance/spark?symbols={part}&range=1d&interval=5m", 15)["spark"]["result"]:
            try:
                out[x["symbol"]] = x["response"][0]["meta"]
            except (KeyError, IndexError, TypeError):
                pass
    return out


def references(stock_names, now=None):
    """KRW per USD, the front gold future, and each stock's price with whether its regular session is open; every 2 minutes,
    20 symbols per call."""
    now = now or time.time()
    if now - _REF["at"] < 120:
        return _REF
    try:
        metas = yahoo_spark(["KRW=X", "GC=F"] + sorted(stock_names))
    except Exception:  # noqa: BLE001 - keep the last good references
        return _REF
    if metas.get("KRW=X", {}).get("regularMarketPrice"):
        _REF["krw"] = float(metas["KRW=X"]["regularMarketPrice"])
    if metas.get("GC=F", {}).get("regularMarketPrice"):
        _REF["gold"] = float(metas["GC=F"]["regularMarketPrice"])
    for sname in stock_names:
        m = metas.get(sname)
        if m and m.get("regularMarketPrice"):
            p = m.get("currentTradingPeriod", {}).get("regular", {})
            _REF["stocks"][sname] = (float(m["regularMarketPrice"]), bool(p and p.get("start", 0) <= now <= p.get("end", 0)))
    _REF["at"] = now
    return _REF


def usd_books(raw, stable, krw, wide=None):
    """{asset: {venue: (bid, ask)}} in USD, only books deep or traded enough to matter and with a spread under 2%;
    the too-wide ones go to `wide`."""
    out, wide = {}, wide if wide is not None else []
    for venue, rows in raw.items():
        best = {}
        for a, quote, bid, ask, depth, vol in rows:
            k = {"USD": 1.0, "USDT": stable.get("USDT", 1.0), "USDC": stable.get("USDC", 1.0), "KRW": 1 / krw if krw else None}[quote]
            if k is None:
                continue
            d_usd, v_usd = (depth * k if depth is not None else None), (vol * k if vol is not None else None)
            if not ((d_usd is not None and d_usd >= MIN_DEPTH) or (v_usd is not None and v_usd >= MIN_VOL)):
                continue
            if ask / bid - 1 > MAX_SPREAD:  # an empty or stale book: its ask or bid is not a price anyone trades at
                wide.append({"asset": a, "venue": venue, "spread": round(ask / bid - 1, 4)})
                continue
            b, s = bid * k, ask * k
            if a not in best or s - b < best[a][1] - best[a][0]:  # several quotes of one asset on a venue: the tightest
                best[a] = (b, s)
        for a, q in best.items():
            out.setdefault(a, {})[venue] = q
    return out


def gaps(books):
    """Per asset: the best buy and sell across venues after taker fees (Korea apart), and venues set aside as outliers."""
    rows, odd = [], []
    for a, v in books.items():
        world = {k: q for k, q in v.items() if k not in KOREA}
        if len(world) < 2:
            continue
        med = statistics.median((b + s) / 2 for b, s in world.values())
        keep = {}
        for k, (b, s) in world.items():
            if abs((b + s) / 2 / med - 1) > OUTLIER:
                odd.append({"asset": a, "venue": k, "off": round((b + s) / 2 / med - 1, 4)})
            else:
                keep[k] = (b, s)
        if len(keep) < 2:
            continue
        buy = min(keep, key=lambda k: keep[k][1] * (1 + FEES[k]))
        sell = max((k for k in keep if k != buy), key=lambda k: keep[k][0] * (1 - FEES[k]))
        net = keep[sell][0] * (1 - FEES[sell]) / (keep[buy][1] * (1 + FEES[buy])) - 1
        rows.append({"asset": a, "buy": buy, "sell": sell, "net": round(net, 5), "venues": len(keep),
                     "kind": "dex" if buy in DEX or sell in DEX else "cex", "spread": round(max(keep[k][0] for k in keep) / min(keep[k][1] for k in keep) - 1, 5)})
    rows.sort(key=lambda r: -r["net"])
    return rows, odd


def korea(books):
    out = []
    for a, v in books.items():
        kr = [(b + s) / 2 for k, (b, s) in v.items() if k in KOREA]
        world = [(b + s) / 2 for k, (b, s) in v.items() if k not in KOREA]
        if kr and len(world) >= 2:
            out.append({"asset": a, "premium": round(statistics.median(kr) / statistics.median(world) - 1, 5), "venues": [k for k in v if k in KOREA]})
    return sorted(out, key=lambda r: -abs(r["premium"]))


def tokens(books, ref):
    """Tokenized stocks and gold: the median of their venues against the real thing."""
    out = []
    for a, v in books.items():
        mids = {k: (b + s) / 2 for k, (b, s) in v.items() if k not in KOREA}
        if not mids:
            continue
        m = statistics.median(mids.values())
        if "·" in a:
            stem = a.split("·")[0]
            r = ref["stocks"].get(stem)
            if not r:
                continue
            out.append({"asset": a, "ref": stem, "premium": round(m / r[0] - 1, 5), "open": r[1], "venues": sorted(mids),
                        "kind": "xStocks" if a.endswith("·x") else "Ondo"})
        elif a in GOLD and ref.get("gold"):
            out.append({"asset": a, "ref": "oro (future, di solito 0,5–1% sopra)", "premium": round(m / ref["gold"] - 1, 5), "open": True, "venues": sorted(mids), "kind": "oro"})
    return sorted(out, key=lambda r: -abs(r["premium"]))


_STATE = {"prev": set(), "sent": {}, "since": {}}


def read_all(now=None):
    now = now or time.time()
    raw, errors = {}, {}
    with ThreadPoolExecutor(8) as ex:
        futs = {n: ex.submit(read_venue, n) for n in VENUES}
        for n, f in futs.items():
            try:
                raw[n] = f.result(timeout=40)
            except Exception as e:  # noqa: BLE001 - one venue down must not stop the read
                errors[n] = type(e).__name__
    raw.update(read_dex(now))
    errors.update(_DEX["errors"])
    stable = {}
    try:
        kt = get("https://api.kraken.com/0/public/Ticker?pair=USDTUSD,USDCUSD")["result"]
        for k, t in kt.items():
            stable["USDT" if "USDT" in k else "USDC"] = (float(t["b"][0]) + float(t["a"][0])) / 2
    except Exception:  # noqa: BLE001
        pass
    stems = {a.split("·")[0] for rows in raw.values() for a, *_ in rows if "·" in a}
    ref = references(stems, now)
    wide = []
    books = usd_books(raw, stable, ref.get("krw"), wide)
    g, odd = gaps(books)
    return {"at": datetime.fromtimestamp(now, timezone.utc).isoformat(timespec="seconds"), "gaps": g, "odd": odd, "korea": korea(books),
            "tokens": tokens(books, ref), "wide": wide[:40], "venues": {n: len(r) for n, r in raw.items()}, "errors": errors, "stable": stable,
            "dex_age": round(now - _DEX["at"]) if _DEX["at"] else None}


def step(now=None, send=None):
    now = now or time.time()
    rec = read_all(now)
    key = lambda r: f"{r['asset']}|{r['buy']}|{r['sell']}"
    big = [r for r in rec["gaps"] if r["net"] >= LOG_FROM]
    seen = {key(r) for r in big}
    for k in list(_STATE["since"]):
        if k not in seen:
            del _STATE["since"][k]
    alerts = []
    for r in big:
        k = key(r)
        _STATE["since"].setdefault(k, rec["at"])
        r["since"] = _STATE["since"][k]
        r["held"] = k in _STATE["prev"]
        if r["held"] and r["net"] >= ALERT[r["kind"]] and (k not in _STATE["sent"] or now - _STATE["sent"][k] >= COOLDOWN):
            _STATE["sent"][k] = now
            alerts.append(r)
    _STATE["prev"] = seen
    day = datetime.fromtimestamp(now, timezone.utc).strftime("%Y-%m-%d")
    with open(folder() / f"{day}.jsonl", "a") as f:
        f.write(json.dumps({"at": rec["at"], "gaps": [{k: r[k] for k in ("asset", "buy", "sell", "net", "kind")} for r in big],
                            "korea": [{"asset": r["asset"], "premium": r["premium"]} for r in rec["korea"][:15]],
                            "tokens": [{"asset": r["asset"], "premium": r["premium"], "open": r["open"]} for r in rec["tokens"]]}) + "\n")
    tmp = folder() / "ultimo.tmp"
    tmp.write_text(json.dumps({**rec, "gaps": rec["gaps"][:60], "alerted": [key(r) for r in alerts]}))
    tmp.replace(folder() / "ultimo.json")
    if alerts and send is not False:
        (send or send_alert)(alerts)
    return rec


def text(alerts):
    from .tg import esc
    lines = ["⚖️ <b>Divario tra exchange</b>"]
    for r in alerts[:6]:
        lines.append(f"{esc(r['asset'])}: compri su {esc(NAMES[r['buy']])}, vendi su {esc(NAMES[r['sell']])}, {100 * r['net']:+.1f}% dopo le commissioni")
    lines.append("Spesso è un portafoglio chiuso o un book sottile: controlla depositi e prelievi. Non testato.")
    return "\n".join(lines)


def send_alert(alerts):
    from .alerts import send_text, sending_enabled
    if sending_enabled():
        send_text(text(alerts))


def riepilogo(days=7, root=None, today=None):
    """For each asset and pair of venues: minutes at 1% or more, how many separate episodes, the longest and the best gap."""
    root = Path(root) if root else folder()
    today = today or datetime.now(timezone.utc).date()
    per = {}
    for i in range(days):
        f = root / f"{(today - timedelta(days=i)).isoformat()}.jsonl"
        if not f.exists():
            continue
        for line in f.read_text().splitlines():
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            t = datetime.fromisoformat(rec["at"])
            for g in rec.get("gaps", []):
                if g["net"] >= .01:
                    per.setdefault((g["asset"], g["buy"], g["sell"]), []).append((t, g["net"]))
    out = []
    for (a, b, s), xs in per.items():
        xs.sort()
        runs, cur = [], [xs[0]]
        for p, q in zip(xs, xs[1:]):
            if (q[0] - p[0]).total_seconds() <= 150:
                cur.append(q)
            else:
                runs.append(cur)
                cur = [q]
        runs.append(cur)
        longest = max(runs, key=len)
        out.append({"asset": a, "buy": b, "sell": s, "minutes": len(xs), "episodes": len(runs), "longest_min": len(longest),
                    "best": round(max(n for _, n in xs), 4), "last": xs[-1][0].isoformat(timespec="minutes")})
    return sorted(out, key=lambda r: (-r["episodes"], -r["minutes"]))


def view():
    """What the app shows: the last read and the recurrence of the last 7 days (cached 10 minutes)."""
    try:
        last = json.loads((folder() / "ultimo.json").read_text())
    except (OSError, ValueError):
        last = None
    now = time.time()
    if now - _VIEW["at"] > 600:
        _VIEW["rec"], _VIEW["at"] = riepilogo(), now
    return {"last": last, "recurrence": _VIEW["rec"][:40], "names": NAMES, "fees": FEES, "alert": ALERT}


_VIEW = {"at": 0, "rec": []}


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "once":
        r = read_all()
        print(json.dumps({"venues": r["venues"], "errors": r["errors"], "stable": r["stable"], "gaps": r["gaps"][:12], "odd": r["odd"][:10],
                          "korea": r["korea"][:6], "tokens": r["tokens"][:12]}, indent=1))
    elif cmd == "riepilogo":
        print(json.dumps(riepilogo()[:30], indent=1))
    else:
        print(__doc__)
