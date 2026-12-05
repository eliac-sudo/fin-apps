"""Classifiche e on chain: the best performers of the year and the state of crypto on chain, from free public sources.

    python -m bzd.classifiche aggiorna     collect everything and save data/classifiche/latest.json (the server's timer: every 4 hours)

- Stocks: every US-listed company above $2 billion from the Nasdaq screener; year-to-date change from Yahoo (20 tickers a call).
- Crypto: CoinGecko's 250 largest coins without stablecoins; year-to-date from Binance's first daily candle of the year.
- Other assets: indices, futures, currencies, bonds and about 70 ETFs (sectors, themes, countries, commodities, credit), from Yahoo.
- On chain: market dominance (CoinGecko), DeFi TVL by chain and protocol, DEX volumes, fees, stablecoins and the largest
  stablecoin yields (DefiLlama), and the Bitcoin network (mempool.space). Dominance is also saved each run, so its trend builds up.

It describes what happened: a stock up 300% this year says nothing about next year.
"""
import json, os, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timezone
from pathlib import Path

from .recorder import BASE

UA = {"User-Agent": "Mozilla/5.0 (bzd research)"}
MIN_CAP = 2e9
N_STOCKS, N_CRYPTO, N_OTHER = 50, 20, 20

OTHER = {
    # indices
    "^GSPC": "S&P 500", "^NDX": "Nasdaq 100", "^RUT": "Russell 2000", "^DJI": "Dow Jones", "^STOXX50E": "Euro Stoxx 50", "^GDAXI": "DAX",
    "FTSEMIB.MI": "FTSE MIB", "^FTSE": "FTSE 100", "^FCHI": "CAC 40", "^N225": "Nikkei 225", "^HSI": "Hang Seng", "^BVSP": "Bovespa", "^KS11": "Kospi",
    # futures
    "GC=F": "Oro", "SI=F": "Argento", "PL=F": "Platino", "PA=F": "Palladio", "HG=F": "Rame", "CL=F": "Petrolio WTI", "BZ=F": "Petrolio Brent",
    "NG=F": "Gas naturale", "ZC=F": "Mais", "ZW=F": "Grano", "ZS=F": "Soia", "KC=F": "Caffè", "CC=F": "Cacao", "SB=F": "Zucchero", "CT=F": "Cotone", "LE=F": "Bovini",
    # currencies
    "EURUSD=X": "EUR/USD", "USDJPY=X": "USD/JPY", "GBPUSD=X": "GBP/USD", "AUDUSD=X": "AUD/USD", "USDCHF=X": "USD/CHF", "USDCAD=X": "USD/CAD", "DX-Y.NYB": "Indice del dollaro",
    # sectors and themes
    "XLK": "Tecnologia (XLK)", "XLF": "Finanza (XLF)", "XLE": "Energia (XLE)", "XLV": "Salute (XLV)", "XLI": "Industria (XLI)", "XLY": "Consumi ciclici (XLY)",
    "XLP": "Consumi di base (XLP)", "XLU": "Utility (XLU)", "XLB": "Materiali (XLB)", "XLRE": "Immobiliare (XLRE)", "XLC": "Comunicazioni (XLC)",
    "SMH": "Semiconduttori (SMH)", "ARKK": "Innovazione (ARKK)", "ITA": "Difesa (ITA)", "XBI": "Biotech (XBI)", "KRE": "Banche regionali (KRE)",
    "URA": "Uranio (URA)", "LIT": "Litio (LIT)", "TAN": "Solare (TAN)", "ICLN": "Energia pulita (ICLN)", "GDX": "Minatori d'oro (GDX)", "GDXJ": "Minatori d'oro junior (GDXJ)",
    "COPX": "Minatori di rame (COPX)", "SIL": "Minatori d'argento (SIL)", "IBIT": "ETF Bitcoin (IBIT)",
    # countries
    "EWJ": "Giappone (EWJ)", "EWG": "Germania (EWG)", "EWU": "Regno Unito (EWU)", "EWZ": "Brasile (EWZ)", "EWW": "Messico (EWW)", "EWY": "Corea (EWY)",
    "EWT": "Taiwan (EWT)", "INDA": "India (INDA)", "MCHI": "Cina (MCHI)", "EWA": "Australia (EWA)", "EWC": "Canada (EWC)", "EWI": "Italia (EWI)", "EWP": "Spagna (EWP)",
    "EWQ": "Francia (EWQ)", "EWL": "Svizzera (EWL)", "EZA": "Sudafrica (EZA)", "TUR": "Turchia (TUR)", "VNM": "Vietnam (VNM)", "ARGT": "Argentina (ARGT)", "EEM": "Emergenti (EEM)",
    # bonds and credit
    "TLT": "Treasury 20+ anni (TLT)", "IEF": "Treasury 7-10 anni (IEF)", "SHY": "Treasury 1-3 anni (SHY)", "TIP": "Treasury indicizzati (TIP)", "HYG": "High yield USA (HYG)",
    "LQD": "Investment grade USA (LQD)", "EMB": "Bond emergenti (EMB)", "BKLN": "Prestiti alle aziende (BKLN)", "BIZD": "Credito privato (BIZD)",
    # commodity ETFs
    "DBA": "Agricoltura (DBA)", "DBC": "Materie prime (DBC)", "UNG": "Gas naturale (UNG)",
}
STABLE_SYMBOLS = {"usdt", "usdc", "dai", "fdusd", "usde", "usds", "tusd", "pyusd", "usdd", "frax", "usd1", "rlusd", "gusd", "busd", "lusd", "susde", "usdtb", "usdf", "usd0", "eurc", "bfusd", "usdg", "xaut", "paxg"}


def store():
    p = Path(os.environ.get("BZD_DATA", BASE / "data")) / "classifiche"
    p.mkdir(parents=True, exist_ok=True)
    return p


def get(url, timeout=60):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return json.load(r)


def num(s):
    try:
        return float(str(s).replace("$", "").replace(",", "").replace("%", ""))
    except ValueError:
        return None


# ---- prices from Yahoo

def spark(symbols, gap=.3):
    """{symbol: (first close of the year, last close, close about a month ago)} from Yahoo's spark endpoint, 20 at a time."""
    out = {}
    syms = list(symbols)
    for i in range(0, len(syms), 20):
        chunk = syms[i:i + 20]
        u = "https://query1.finance.yahoo.com/v8/finance/spark?" + urllib.parse.urlencode({"symbols": ",".join(chunk), "range": "ytd", "interval": "1d"})
        try:
            data = get(u, 30)
        except (urllib.error.URLError, ValueError, TimeoutError):
            time.sleep(2)
            continue
        for s, v in data.items():
            c = [x for x in (v or {}).get("close") or [] if x is not None]
            if len(c) >= 5:
                out[s] = (c[0], c[-1], c[-22] if len(c) >= 22 else c[0])
        time.sleep(gap)
    return out


def change(a, b):
    return None if not a or b is None else 100 * (b / a - 1)


# ---- the three rankings

def stocks(log=print):
    rows = get("https://api.nasdaq.com/api/screener/stocks?tableonly=true&download=true")["data"]["rows"]
    bad = ("WARRANT", "PREFERRED", "UNIT", "RIGHT", "DEPOSITARY SHARES REPRESENTING", "NOTES DUE")
    keep = {}
    for r in rows:
        cap, sym, name = num(r.get("marketCap")), r.get("symbol", ""), r.get("name", "")
        if not cap or cap < MIN_CAP or not sym or "^" in sym or "/" in sym or any(b in name.upper() for b in bad):
            continue
        keep[sym.replace(".", "-")] = {"symbol": sym, "name": name.replace(" Common Stock", "").replace(" Class A", "")[:60], "sector": r.get("sector") or "",
                                       "industry": r.get("industry") or "", "cap": cap, "country": r.get("country") or ""}
    log(f"azioni sopra {MIN_CAP / 1e9:.0f} mld: {len(keep)}", flush=True)
    px = spark(keep)
    out = []
    for s, (first, last, month) in px.items():
        k = keep.get(s)
        if k:
            out.append({**k, "price": last, "ytd": change(first, last), "m1": change(month, last)})
    out.sort(key=lambda r: -(r["ytd"] or -1e9))
    return {"top": out[:N_STOCKS], "bottom": out[-10:][::-1], "universe": len(keep), "priced": len(out)}


def year_open(sym, jan1, price):
    """The open of the first daily candle of the year, from Binance, else Bybit, else OKX (all free, no key). The same ticker
    can be a different token on another exchange, so the exchange's latest close must be within 10% of CoinGecko's price."""
    def binance():
        k = get(f"https://data-api.binance.vision/api/v3/klines?symbol={sym}USDT&interval=1d&startTime={jan1}&limit=1000", 20)
        return int(k[0][0]), float(k[0][1]), float(k[-1][4])

    def bybit():
        k = get(f"https://api.bybit.com/v5/market/kline?category=spot&symbol={sym}USDT&interval=D&start={jan1}&limit=1000", 20)["result"]["list"]
        return int(k[-1][0]), float(k[-1][1]), float(k[0][4])

    def okx():
        first = get(f"https://www.okx.com/api/v5/market/history-candles?instId={sym}-USDT&bar=1D&after={jan1 + 86400000}&limit=1", 20)["data"][0]
        last = get(f"https://www.okx.com/api/v5/market/candles?instId={sym}-USDT&bar=1D&limit=1", 20)["data"][0]
        return int(first[0]), float(first[1]), float(last[4])

    for source in (binance, bybit, okx):
        try:
            t0, first, last = source()
        except (urllib.error.URLError, ValueError, TimeoutError, KeyError, IndexError, TypeError):
            continue
        if abs(t0 - jan1) <= 86400000 and first > 0 and abs(last / price - 1) < 0.10:
            return first
    return None


def crypto(now, log=print):
    coins = get("https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&order=market_cap_desc&per_page=250&page=1&price_change_percentage=7d,30d,1y")
    jan1 = int(datetime(now.year, 1, 1, tzinfo=timezone.utc).timestamp() * 1000)
    out = []
    for c in coins:
        sym = (c.get("symbol") or "").lower()
        price = c.get("current_price")
        if sym in STABLE_SYMBOLS or not price or (0.97 < price < 1.03 and "usd" in sym):
            continue
        first = year_open(sym.upper(), jan1, price)
        ytd = change(first, price) if first else None
        out.append({"symbol": sym.upper(), "name": (c.get("name") or "").replace("\u200b", "").strip(), "price": price, "cap": c.get("market_cap"), "rank": c.get("market_cap_rank"),
                    "ytd": ytd, "d7": c.get("price_change_percentage_7d_in_currency"), "d30": c.get("price_change_percentage_30d_in_currency"),
                    "y1": c.get("price_change_percentage_1y_in_currency")})
        time.sleep(.15)
    have = sorted([c for c in out if c["ytd"] is not None], key=lambda r: -r["ytd"])
    log(f"cripto: {len(out)}, con prezzo al 1° gennaio (Binance, Bybit o OKX): {len(have)}", flush=True)
    return {"top": have[:N_CRYPTO], "bottom": have[-10:][::-1], "universe": len(out), "priced": len(have)}


def others(log=print):
    px = spark(OTHER)
    out = [{"symbol": s, "name": OTHER[s], "price": last, "ytd": change(first, last), "m1": change(month, last)} for s, (first, last, month) in px.items()]
    out.sort(key=lambda r: -(r["ytd"] or -1e9))
    log(f"altri asset: {len(out)} su {len(OTHER)}", flush=True)
    return {"top": out[:N_OTHER], "bottom": out[-10:][::-1], "all": out, "universe": len(OTHER), "priced": len(out)}


# ---- on chain

def dominance(now):
    g = get("https://api.coingecko.com/api/v3/global")["data"]
    pc = g.get("market_cap_percentage") or {}
    stable = sum(v for k, v in pc.items() if k in STABLE_SYMBOLS - {"xaut", "paxg"})
    row = {"ts": now.isoformat(timespec="seconds"), "total": (g.get("total_market_cap") or {}).get("usd"), "volume": (g.get("total_volume") or {}).get("usd"),
           "change_24h": g.get("market_cap_change_percentage_24h_usd"), "btc": pc.get("btc"), "eth": pc.get("eth"), "usdt": pc.get("usdt"), "stable": stable,
           "others": 100 - (pc.get("btc") or 0) - (pc.get("eth") or 0) - stable, "coins": g.get("active_cryptocurrencies")}
    hist = store() / "dominance.jsonl"
    with open(hist, "a") as f:
        f.write(json.dumps(row) + "\n")
    rows = [json.loads(x) for x in hist.read_text().splitlines() if x.strip()]

    def ago(days):
        cut = (now.timestamp() - days * 86400)
        old = [r for r in rows if datetime.fromisoformat(r["ts"]).timestamp() <= cut]
        return old[-1] if old else None
    for d in (1, 7, 30):
        o = ago(d)
        row[f"chg_{d}d"] = {k: (row[k] - o[k]) if o and o.get(k) is not None and row.get(k) is not None else None for k in ("btc", "eth", "stable", "others")}
    row["history"] = [{k: r.get(k) for k in ("ts", "btc", "eth", "stable", "others")} for r in rows[-400:]]
    return row


def defi():
    chains = get("https://api.llama.fi/v2/chains")
    total = sum(c.get("tvl") or 0 for c in chains)
    top_chains = [{"name": c["name"], "tvl": c["tvl"], "share": 100 * c["tvl"] / total if total else None, "token": c.get("tokenSymbol")}
                  for c in sorted(chains, key=lambda c: -(c.get("tvl") or 0))[:12]]
    protos = [p for p in get("https://api.llama.fi/protocols") if p.get("category") not in ("CEX", "Chain") and p.get("tvl")]
    top_protos = [{"name": p["name"], "category": p.get("category"), "tvl": p["tvl"], "d1": p.get("change_1d"), "d7": p.get("change_7d"),
                   "chains": len(p.get("chains") or []), "mcap": p.get("mcap")} for p in sorted(protos, key=lambda p: -p["tvl"])[:15]]
    movers = sorted([p for p in protos if p["tvl"] > 1e8 and p.get("change_7d") is not None], key=lambda p: -p["change_7d"])
    tvl_movers = {"up": [{"name": p["name"], "category": p.get("category"), "tvl": p["tvl"], "d7": p["change_7d"]} for p in movers[:8]],
                  "down": [{"name": p["name"], "category": p.get("category"), "tvl": p["tvl"], "d7": p["change_7d"]} for p in movers[-8:][::-1]]}
    return {"tvl_total": total, "chains": top_chains, "protocols": top_protos, "movers": tvl_movers}


def overview(kind, n=12):
    d = get(f"https://api.llama.fi/overview/{kind}?excludeTotalDataChart=true&excludeTotalDataChartBreakdown=true")
    ps = [p for p in d.get("protocols") or [] if p.get("total24h")]
    return {"total24h": d.get("total24h"), "total7d": d.get("total7d"), "total30d": d.get("total30d"), "change_1d": d.get("change_1d"),
            "change_7dover7d": d.get("change_7dover7d"), "change_30dover30d": d.get("change_30dover30d"),
            "top": [{"name": p.get("displayName") or p.get("name"), "category": p.get("category"), "d24": p.get("total24h"), "d7": p.get("total7d"), "chg7": p.get("change_7dover7d") if p.get("change_7dover7d") is not None else p.get("change_7d"),
                     "chains": len(p.get("chains") or [])} for p in sorted(ps, key=lambda p: -(p.get("total24h") or 0))[:n]]}


def stables():
    d = get("https://stablecoins.llama.fi/stablecoins?includePrices=false")["peggedAssets"]
    val = lambda a, k: sum(v for v in (a.get(k) or {}).values() if isinstance(v, (int, float)))
    rows = [{"name": a["name"], "symbol": a["symbol"], "now": val(a, "circulating"), "day": val(a, "circulatingPrevDay"), "week": val(a, "circulatingPrevWeek"),
             "month": val(a, "circulatingPrevMonth"), "peg": a.get("pegType")} for a in d]
    rows = [r for r in rows if r["now"]]
    usd = [r for r in rows if r["peg"] == "peggedUSD"]
    tot = {k: sum(r[k] for r in usd) for k in ("now", "day", "week", "month")}
    top = sorted(rows, key=lambda r: -r["now"])[:8]
    return {"total": tot["now"], "chg_1d": change(tot["day"], tot["now"]), "chg_7d": change(tot["week"], tot["now"]), "chg_30d": change(tot["month"], tot["now"]),
            "top": [{"name": r["name"], "symbol": r["symbol"], "supply": r["now"], "chg_7d": change(r["week"], r["now"]), "chg_30d": change(r["month"], r["now"])} for r in top]}


def yields():
    pools = get("https://yields.llama.fi/pools").get("data") or []
    st = [p for p in pools if p.get("stablecoin") and (p.get("tvlUsd") or 0) > 1e8 and p.get("apy") is not None and p.get("ilRisk") == "no"]
    return [{"project": p["project"], "chain": p["chain"], "symbol": p["symbol"], "tvl": p["tvlUsd"], "apy": p["apy"], "apy_30d": p.get("apyMean30d")}
            for p in sorted(st, key=lambda p: -p["apy"])[:12]]


def bitcoin():
    hr = get("https://mempool.space/api/v1/mining/hashrate/3m")
    h = hr.get("hashrates") or []
    now_h = (h[-1] or {}).get("avgHashrate") if h else None
    old_h = (h[-31] or {}).get("avgHashrate") if len(h) > 31 else None
    adj = get("https://mempool.space/api/v1/difficulty-adjustment")
    fees = get("https://mempool.space/api/v1/fees/recommended")
    try:
        st = get("https://api.blockchain.info/stats")
    except (urllib.error.URLError, ValueError):
        st = {}
    return {"hashrate_eh": now_h / 1e18 if now_h else None, "hashrate_chg_30d": change(old_h, now_h), "difficulty_next": adj.get("difficultyChange"),
            "difficulty_progress": adj.get("progressPercent"), "fee_fast": fees.get("fastestFee"), "fee_hour": fees.get("hourFee"),
            "tx_24h": st.get("n_tx"), "blocks_24h": st.get("n_blocks_mined")}


def collect(now=None, log=print):
    """Each part on its own: one source failing leaves the others, and the last good value of that part is kept."""
    now = now or datetime.now(timezone.utc)
    p = store() / "latest.json"
    old = json.loads(p.read_text()) if p.exists() else {}
    out = {"at": now.isoformat(timespec="seconds"), "errors": {}}
    parts = [("stocks", lambda: stocks(log)), ("crypto", lambda: crypto(now, log)), ("others", lambda: others(log)), ("dominance", lambda: dominance(now)),
             ("defi", defi), ("dex", lambda: overview("dexs")), ("fees", lambda: overview("fees")), ("stables", stables), ("yields", yields), ("bitcoin", bitcoin)]
    for name, fn in parts:
        try:
            out[name] = fn()
        except Exception as e:
            out["errors"][name] = f"{type(e).__name__}: {str(e)[:120]}"
            if name in old:
                out[name] = old[name]
                out["errors"][name] += " (tengo il dato precedente)"
            log(f"{name}: {out['errors'][name]}", flush=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(out, ensure_ascii=False))
    tmp.rename(p)
    return out


def view():
    p = store() / "latest.json"
    return json.loads(p.read_text()) if p.exists() else {"missing": True}


def main(argv):
    if argv and argv[0] == "aggiorna":
        out = collect()
        print("fatto", out["at"], "errori:", out["errors"] or "nessuno")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
