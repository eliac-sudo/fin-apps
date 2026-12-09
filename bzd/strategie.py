"""The Strategie tab (in the lab): what held in the tests, shown as information, never as a trade signal.

    funding     what funding pays now on BTC and ETH (Hyperliquid from the recorder, Binance from its public API) and on
                Hyperliquid's stock perpetuals, against T-bills (v14, v16)
    listings    new perpetuals on Binance, Bybit and Hyperliquid in the last 60 days and the ones announced: names and
                dates only, no prices, so the forward tests stay unseen (v19, v22, v23, v24)
    prove       the forward tests running and when each is judged

    python -m bzd.strategie      prints the view
"""
import gzip, json, os, sys, urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .recorder import BASE

DATA = Path(os.environ.get("BZD_DATA", BASE / "data"))
YEAR_HOURS = 24 * 365
US_EXCHANGES = {"NMS", "NGM", "NCM", "NYQ", "PCX", "ASE", "BTS", "NAS", "NYS", "PNK"}
STABLE = {"USDC", "TUSD", "BUSD", "FDUSD", "USDP", "USDE", "USD1", "RLUSD"}
FWD_START = "2026-12-10"

# The forward tests, in the order they are judged. Looks are those frozen in each config.
PROVE = [
    {"id": "v9", "name": "Copiare i 20 migliori trader di Hyperliquid", "since": "2026-11-26", "look": "verso il 25 gennaio 2027 (60 giorni), poi a 120 giorni"},
    {"id": "v15", "name": "Carry su BTC ed ETH su Hyperliquid, contro i T-bill", "since": FWD_START, "look": "10 giugno 2027"},
    {"id": "v16", "name": "Funding sui perpetui di azioni di Hyperliquid", "since": FWD_START, "look": "10 giugno 2027"},
    {"id": "v19", "name": "Short sulle monete nuove di Hyperliquid (solo ingresso e uscita)", "since": FWD_START, "look": "dal 10 giugno 2027, con 12 mesi di quotazioni"},
    {"id": "v22", "name": "Short sulle monete nuove di Binance (solo ingresso e uscita)", "since": FWD_START, "look": "10 luglio 2027, poi 10 gennaio 2028"},
    {"id": "v23", "name": "Short sulle monete nuove di Bybit (solo ingresso e uscita)", "since": FWD_START, "look": "10 luglio 2027, poi 10 gennaio 2028"},
    {"id": "v24", "name": "Short sulle monete nuove con stop a +50%, conto giorno per giorno", "since": FWD_START, "look": "10 luglio 2027, poi 10 gennaio 2028"},
    {"id": "v8", "name": "Prezzo basso nell'anno e impatto alto (v6, v7)", "since": "2026-11-25", "look": "a 20, 40 e 60 episodi, al più tardi il 24 novembre 2028"},
]


def get(url):
    return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=20).read())


def snapshots(dex, days, every=4):
    """[(time, {name: ctx})] from the recorder's Hyperliquid snapshots of the last `days` days, one file in `every`."""
    root = DATA / "raw" / f"hl_ctx_{dex}"
    out = []
    today = datetime.now(timezone.utc).date()
    for k in range(days, -1, -1):
        d = today - timedelta(days=k)
        folder = root / d.isoformat()
        for f in sorted(folder.glob("*.json.gz"))[::every] if folder.exists() else []:
            try:
                meta, ctxs = json.loads(gzip.decompress(f.read_bytes()))[:2]
            except (OSError, ValueError):
                continue
            t = datetime.fromisoformat(f"{d.isoformat()}T{f.name[:2]}:{f.name[2:4]}:{f.name[4:6]}+00:00")
            out.append((t, {a["name"]: c for a, c in zip(meta["universe"], ctxs)}))
    return out


def mean_funding(snaps, name):
    """Hourly funding averaged over the snapshots, as a yearly rate."""
    v = [float(c[name]["funding"]) for _, c in snaps if name in c and c[name].get("funding") is not None]
    return sum(v) / len(v) * YEAR_HOURS if v else None


def tbill():
    import pandas as pd
    d = pd.read_csv(DATA / "hist" / "macro" / "DTB3.csv.gz")
    v = pd.to_numeric(d.iloc[:, 1], errors="coerce").dropna()
    return float(v.iloc[-1]) / 100 if len(v) else None


def binance_funding(sym, days=7):
    x = get(f"https://fapi.binance.com/fapi/v1/fundingRate?symbol={sym}&limit=1000&startTime={int((datetime.now(timezone.utc) - timedelta(days=days)).timestamp() * 1000)}")
    v = [float(r["fundingRate"]) for r in x]
    return sum(v) / days * 365 if v else None


def us_stocks(names):
    """xyz names that v16's Yahoo cache says are US stocks or ETFs (no network)."""
    out = []
    for n in names:
        p = DATA / "v16" / f"yahoo_{n}.json"
        try:
            m = json.loads(p.read_text())["chart"]["result"][0]["meta"]
        except (OSError, ValueError, KeyError, TypeError, IndexError):
            continue
        if m.get("instrumentType") in ("EQUITY", "ETF") and m.get("exchangeName") in US_EXCHANGES:
            out.append(n)
    return out


def funding(errors):
    main, xyz = snapshots("main", 7), snapshots("xyz", 7)
    rows = []
    for coin in ("BTC", "ETH"):
        rows.append({"name": coin, "venue": "Hyperliquid", "d7": mean_funding(main, coin), "d1": mean_funding(main[-24:], coin)})
        try:
            rows.append({"name": coin, "venue": "Binance", "d7": binance_funding(coin + "USDT"), "d1": binance_funding(coin + "USDT", 1)})
        except Exception as e:  # the page says which source is missing
            errors["binance_funding"] = type(e).__name__
    stocks = us_stocks(sorted({n.split(":", 1)[1] for _, c in xyz[-1:] for n in c})) if xyz else []
    per = sorted((r for r in ((n, mean_funding(xyz, "xyz:" + n)) for n in stocks) if r[1] is not None), key=lambda r: r[1])
    tb = tbill()
    basket = None
    if per:
        vals = [v for _, v in per]
        basket = {"n": len(vals), "mean": sum(vals) / len(vals), "median": vals[len(vals) // 2],
                  "share_above_tbill": sum(v > tb for v in vals) / len(vals) if tb is not None else None}
    return {"tbill": tb, "rows": rows, "stocks": basket, "snapshots": len(main), "from": main[0][0].isoformat() if main else None}


def hl_new(days=60):
    """Hyperliquid names first seen in the recorder's snapshots within the window (the first day is the baseline)."""
    snaps = snapshots("main", days, every=16)
    if not snaps:
        return [], None
    seen, out = set(snaps[0][1]), []
    for t, c in snaps[1:]:
        for n in c:
            if n not in seen:
                seen.add(n)
                out.append({"coin": n, "exchange": "Hyperliquid", "date": t.date().isoformat()})
    return out, snaps[0][0].date().isoformat()


def listings(errors, days=60):
    now = datetime.now(timezone.utc)
    cut = (now - timedelta(days=days)).timestamp() * 1000
    out = []
    try:
        for a in get("https://fapi.binance.com/fapi/v1/exchangeInfo")["symbols"]:
            if a.get("contractType") == "PERPETUAL" and a.get("underlyingType") == "COIN" and a["symbol"].endswith("USDT") and a.get("baseAsset") not in STABLE and a.get("onboardDate", 0) >= cut:
                out.append({"coin": a["baseAsset"], "exchange": "Binance", "date": datetime.fromtimestamp(a["onboardDate"] / 1000, timezone.utc).date().isoformat()})
    except Exception as e:
        errors["binance_listings"] = type(e).__name__
    try:
        cur = ""
        while True:
            x = get("https://api.bybit.com/v5/market/instruments-info?category=linear&limit=1000" + (f"&cursor={cur}" if cur else ""))["result"]
            for a in x["list"]:
                if (a.get("contractType") == "LinearPerpetual" and a.get("symbolType") not in ("stock", "ETF", "commodity", "forex") and a["symbol"].endswith("USDT")
                        and a.get("baseCoin") not in STABLE and int(a.get("launchTime", 0)) >= cut):
                    out.append({"coin": a["baseCoin"], "exchange": "Bybit", "date": datetime.fromtimestamp(int(a["launchTime"]) / 1000, timezone.utc).date().isoformat()})
            cur = x.get("nextPageCursor")
            if not cur:
                break
    except Exception as e:
        errors["bybit_listings"] = type(e).__name__
    hl, hl_from = hl_new(days)
    out += hl
    today = now.date().isoformat()
    for r in out:
        r["upcoming"] = r["date"] > today
        r["in_test"] = r["date"] >= FWD_START
    out.sort(key=lambda r: (r["date"], r["exchange"]), reverse=True)
    counts = {ex: sum(1 for r in out if r["exchange"] == ex and r["in_test"] and not r["upcoming"]) for ex in ("Binance", "Bybit", "Hyperliquid")}
    return {"rows": out, "days": days, "hl_from": hl_from, "in_test": counts}


def view():
    errors = {}
    res = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "prove": PROVE, "errors": errors}
    for k, fn in (("funding", funding), ("listings", listings)):
        try:
            res[k] = fn(errors)
        except Exception as e:
            errors[k] = type(e).__name__
            res[k] = None
    return res


if __name__ == "__main__":
    print(json.dumps(view(), indent=1, ensure_ascii=False, default=str))
    sys.exit(0)
