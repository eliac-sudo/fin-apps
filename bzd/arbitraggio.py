"""Arbitrage watch (asked by the user on 15 Dec 2026, after Kraken's Canadian dollar books broke on 20–21 Nov 2026).

Every minute it reads public prices, no keys, and measures two kinds of gap:

    fiat books   on Kraken, every coin quoted in a local currency (CAD, EUR, GBP, AUD, CHF, JPY) against the same coin in USD
                 times the real exchange rate; Kraken's own FX and stablecoin books against the real rate too. On 20–21 Nov the
                 whole CAD complex sat up to 70% off the real rate for about 14 hours, and only someone already holding CAD on
                 Kraken could use it: deposits are capped and slow.
    exchanges    BTC and ETH: the best bid on one exchange against the best ask on another (Kraken, Coinbase, Bitstamp in USD;
                 Binance, Bybit, OKX in USDT, turned into USD with Kraken's USDT/USD), net of both taker fees.

A gap must hold on two reads in a row to count, so one stale quote can't fire it. When one does, the order book of that pair is read
to see how much could have been traded. Everything goes to data/arbitraggio/ for the test (v25); a big one goes to Telegram, once per
pair every 6 hours. It watches and records; it can't trade.

    python -m bzd.arbitraggio run      loop, the bzd-arbitraggio service
    python -m bzd.arbitraggio once     one read, printed
"""
import json, os, sys, time, urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .recorder import BASE

COINS = {"XBT": "BTC", "ETH": "ETH", "SOL": "SOL", "XRP": "XRP"}
FIATS = ("CAD", "EUR", "GBP", "AUD", "CHF", "JPY")
STABLES = ("USDT", "USDC")
FX_YAHOO = {"CAD": "CAD=X", "EUR": "EUR=X", "GBP": "GBP=X", "AUD": "AUD=X", "CHF": "CHF=X", "JPY": "JPY=X"}  # local currency per USD
FX_EVERY = 900  # seconds; the real rates move little in 15 minutes, and Yahoo's answer is heavy
FEES = {"kraken": .004, "coinbase": .006, "bitstamp": .004, "binance": .001, "bybit": .001, "okx": .001}  # taker, entry tier
ALERT_FIAT = .05  # a local-currency book this far from fair, after Kraken's fee
ALERT_CROSS = .01  # a cross-exchange gap this large after both fees
LOG_FROM = .01  # gaps this large are written to the day's file
COOLDOWN = 6 * 3600
UA = {"User-Agent": "Mozilla/5.0"}


def get(url, timeout=15):
    return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout).read())


def root():
    d = Path(os.environ.get("BZD_DATA", BASE / "data")) / "arbitraggio"
    d.mkdir(parents=True, exist_ok=True)
    return d


def kraken_pairs():
    """{our name: Kraken altname} for every coin, FX and stablecoin book we watch."""
    out = {}
    for k, c in COINS.items():
        for f in ("USD",) + FIATS + STABLES:
            out[f"{c}/{f}"] = k + f
    for f in FIATS:
        out[f"USD/{f}"] = "USD" + f
        for s in STABLES:
            out[f"{s}/{f}"] = s + f
    out["EUR/USD"], out["GBP/USD"], out["AUD/USD"] = "EURUSD", "GBPUSD", "AUDUSD"
    for s in STABLES:
        out[f"{s}/USD"] = s + "USD"
    return out


def kraken_quotes(names):
    """{our name: (bid, ask)} from one Ticker call. Pairs Kraken doesn't list are left out."""
    alt = {v: k for k, v in names.items()}
    res = get("https://api.kraken.com/0/public/Ticker")["result"]
    meta = get("https://api.kraken.com/0/public/AssetPairs")["result"] if not _ALT else None
    if meta:
        _ALT.update({k: v.get("altname") for k, v in meta.items()})
    out = {}
    for k, t in res.items():
        a = _ALT.get(k, k)
        if a in alt:
            out[alt[a]] = (float(t["b"][0]), float(t["a"][0]))
    return out


_ALT = {}


def cross_quotes():
    """{(exchange, coin): (bid, ask, quote currency)} for BTC and ETH on the big exchanges. A missing exchange is skipped."""
    out = {}
    calls = {
        "coinbase": lambda c: (lambda t: (float(t["bid"]), float(t["ask"]), "USD"))(get(f"https://api.exchange.coinbase.com/products/{c}-USD/ticker")),
        "bitstamp": lambda c: (lambda t: (float(t["bid"]), float(t["ask"]), "USD"))(get(f"https://www.bitstamp.net/api/v2/ticker/{c.lower()}usd/")),
        "binance": lambda c: (lambda t: (float(t["bidPrice"]), float(t["askPrice"]), "USDT"))(get(f"https://api.binance.com/api/v3/ticker/bookTicker?symbol={c}USDT")),
        "bybit": lambda c: (lambda t: (float(t["bid1Price"]), float(t["ask1Price"]), "USDT"))(get(f"https://api.bybit.com/v5/market/tickers?category=spot&symbol={c}USDT")["result"]["list"][0]),
        "okx": lambda c: (lambda t: (float(t["bidPx"]), float(t["askPx"]), "USDT"))(get(f"https://www.okx.com/api/v5/market/ticker?instId={c}-USDT")["data"][0]),
    }
    for ex, fn in calls.items():
        for c in ("BTC", "ETH"):
            try:
                out[(ex, c)] = fn(c)
            except Exception:  # noqa: BLE001 - one exchange down must not stop the read
                pass
    return out


_FX = {"at": 0, "rates": {}}


def real_fx(now=None):
    """{fiat: units per USD} from Yahoo, at most every FX_EVERY seconds; the last good value is kept when a read fails."""
    now = now or time.time()
    if now - _FX["at"] >= FX_EVERY:
        for f, sym in FX_YAHOO.items():
            try:
                m = get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?interval=1d&range=5d")["chart"]["result"][0]["meta"]
                _FX["rates"][f] = (float(m["regularMarketPrice"]), int(m.get("regularMarketTime") or 0))
            except Exception:  # noqa: BLE001
                pass
        _FX["at"] = now
    return _FX["rates"]


def mid(q):
    return (q[0] + q[1]) / 2


def fiat_gaps(k, fx):
    """Rows for every Kraken book quoted in a local currency or stablecoin: how far its bid and ask sit from fair.
    cheap = how much below fair you could buy (ask), rich = how much above fair you could sell (bid); both net of Kraken's fee."""
    rows = []
    usdt = mid(k["USDT/USD"]) if "USDT/USD" in k else 1.0
    usdc = mid(k["USDC/USD"]) if "USDC/USD" in k else 1.0
    per_usd = {f: fx[f][0] for f in fx}
    per_usd.update({"USDT": 1 / usdt, "USDC": 1 / usdc, "USD": 1.0})
    for name, (bid, ask) in k.items():
        base, quote = name.split("/")
        if quote not in per_usd or quote == "USD" and base in COINS.values():
            continue
        if base in COINS.values():
            ref = k.get(f"{base}/USD")
            if not ref:
                continue
            fair = mid(ref) * per_usd[quote]
        elif base in ("USD",) + STABLES:
            fair = per_usd[quote] / (1 if base == "USD" else per_usd[base])
        elif quote == "USD" and base in fx:  # EUR/USD, GBP/USD, AUD/USD: USD per unit
            fair = 1 / per_usd[base]
        else:
            continue
        if not fair or bid <= 0 or ask <= 0:
            continue
        fee = FEES["kraken"] * (2 if base in COINS.values() else 1)  # a coin trip needs the USD leg too
        rows.append({"kind": "fiat", "pair": name, "fair": fair, "bid": bid, "ask": ask, "q_per_usd": per_usd[quote],
                     "cheap": 1 - ask / fair - fee, "rich": bid / fair - 1 - fee})
    return rows


def cross_gaps(k, x):
    """Rows for BTC and ETH: buy at the best ask on one exchange, sell at the best bid on another, after both fees."""
    usdt = mid(k["USDT/USD"]) if "USDT/USD" in k else 1.0
    rows = []
    for coin in ("BTC", "ETH"):
        books = {ex: (b, a, q) for (ex, c), (b, a, q) in x.items() if c == coin}
        if f"{coin}/USD" in k:
            books["kraken"] = (*k[f"{coin}/USD"], "USD")
        usd = {ex: (b * (usdt if q == "USDT" else 1), a * (usdt if q == "USDT" else 1)) for ex, (b, a, q) in books.items()}
        if len(usd) < 2:
            continue
        buy = min(usd, key=lambda e: usd[e][1] * (1 + FEES[e]))
        sell = max((e for e in usd if e != buy), key=lambda e: usd[e][0] * (1 - FEES[e]))
        net = usd[sell][0] * (1 - FEES[sell]) / (usd[buy][1] * (1 + FEES[buy])) - 1
        rows.append({"kind": "cross", "pair": f"{coin} {buy}→{sell}", "buy": buy, "sell": sell, "ask": usd[buy][1], "bid": usd[sell][0], "net": net})
    return rows


def edge(r):
    return r["net"] if r["kind"] == "cross" else max(r["cheap"], r["rich"])


def read_once(now=None):
    now = now or datetime.now(timezone.utc)
    k = kraken_quotes(kraken_pairs())
    fx = real_fx()
    rows = fiat_gaps(k, fx) + cross_gaps(k, cross_quotes())
    return {"at": now.isoformat(timespec="seconds"), "fx": {f: v[0] for f, v in fx.items()}, "rows": rows}


_STATE = {"prev": set(), "sent": {}}


def step(now=None, send=None):
    """One read: keep the rows over the logging floor, mark those that held on two reads, send the big ones. Returns the record."""
    now = now or datetime.now(timezone.utc)
    rec = read_once(now)
    big = [r for r in rec["rows"] if edge(r) >= LOG_FROM]
    seen = {r["pair"] for r in big}
    for r in big:
        r["held"], r["alert"] = r["pair"] in _STATE["prev"], False
        limit = ALERT_CROSS if r["kind"] == "cross" else ALERT_FIAT
        if r["held"] and edge(r) >= limit:
            if r["kind"] == "fiat":
                r["usd_size"] = size_usd(r)
            if now.timestamp() - _STATE["sent"].get(r["pair"], 0) >= COOLDOWN:
                _STATE["sent"][r["pair"]] = now.timestamp()
                r["alert"] = True
    _STATE["prev"] = seen
    out = {"at": rec["at"], "fx": rec["fx"], "rows": big, "n": len(rec["rows"]),
           "top": sorted(({"pair": r["pair"], "edge": round(edge(r), 5)} for r in rec["rows"]), key=lambda r: -r["edge"])[:5]}
    with open(root() / f"{now:%Y-%m-%d}.jsonl", "a") as f:
        f.write(json.dumps(out) + "\n")
    (root() / "ultimo.json").write_text(json.dumps(out))
    alerts = [r for r in big if r.get("alert")]
    if alerts and send is not False:
        (send or send_alert)(alerts)
    return out


def size_usd(r):
    """USD that could be traded past fair right now (after Kraken's fee), from the top 100 levels of the pair's Kraken book."""
    try:
        alt = kraken_pairs()[r["pair"]]
        book = list(get(f"https://api.kraken.com/0/public/Depth?pair={alt}&count=100")["result"].values())[0]
    except Exception:  # noqa: BLE001
        return None
    fair, fee, buying = r["fair"], FEES["kraken"], r["cheap"] >= r["rich"]
    levels = [(float(p), float(v)) for p, v, _ in (book["asks"] if buying else book["bids"])]
    good = [(p, v) for p, v in levels if (p < fair * (1 - fee) if buying else p > fair * (1 + fee))]
    return round(sum(p * v for p, v in good) / r["q_per_usd"], 2)


def text(alerts):
    from .tg import esc
    lines = ["⚖️ <b>Possibile arbitraggio</b>"]
    for r in alerts:
        if r["kind"] == "cross":
            lines.append(f"{esc(r['pair'])}: {100 * r['net']:+.1f}% dopo le commissioni")
        else:
            side = "si compra sotto il giusto" if r["cheap"] >= r["rich"] else "si vende sopra il giusto"
            lines.append(f"Kraken {esc(r['pair'])}: {side} del {100 * edge(r):.0f}%" + (f", ~{r['usd_size']:,.0f} $ nel book".replace(",", ".") if r.get("usd_size") else ""))
    lines.append("Serve avere già la valuta sull'exchange. Non testato: v25 lo misura.")
    return "\n".join(lines)


def send_alert(alerts):
    from .alerts import send_text, sending_enabled
    if sending_enabled():
        send_text(text(alerts))


def run_multi():
    """The multi-exchange watch (bzd/arbmulti.py), once a minute in its own thread so a slow DEX read never delays Kraken."""
    from . import arbmulti
    while True:
        t = time.time()
        try:
            arbmulti.step()
        except Exception as e:  # noqa: BLE001
            print(f"{datetime.now(timezone.utc):%Y-%m-%d %H:%M} multi errore: {type(e).__name__}: {e}", flush=True)
        time.sleep(max(5, 60 - (time.time() - t)))


def run():
    import threading
    threading.Thread(target=run_multi, daemon=True, name="arbmulti").start()
    while True:
        t = time.time()
        try:
            step()
        except Exception as e:  # noqa: BLE001 - a bad minute must not stop the watch
            print(f"{datetime.now(timezone.utc):%Y-%m-%d %H:%M} errore: {type(e).__name__}: {e}", flush=True)
        time.sleep(max(5, 60 - (time.time() - t)))


def main(argv):
    if argv[:1] == ["run"]:
        run()
        return 0
    if argv[:1] == ["once"]:
        rec = read_once()
        print(json.dumps({"fx": rec["fx"], "n": len(rec["rows"]), "top": sorted(rec["rows"], key=lambda r: -edge(r))[:8]}, indent=1, default=str))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
