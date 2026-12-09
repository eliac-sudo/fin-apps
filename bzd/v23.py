"""Pre-registration v23 (docs/PREREGISTRAZIONE_v23.md): the new-listing short on Bybit, and which new coins fall the most.

    python -m bzd.v23 storico --confirm     once
    python -m bzd.v23 stato                 forward test on Bybit: number of new listings only
    python -m bzd.v23 giudizio --confirm    forward test, at each look of config/setups_v23_futuro.json

Rules in config/setups_v23.json, whose SHA-256 is written in the pre-registration. Bybit downloads cached in data/v23;
the Binance part (H2's overlap, H5) reuses v22's cache in data/v22.
"""
import hashlib, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from . import v22
from .recorder import BASE
from .v17 import holm, one_sided

CONFIG = BASE / "config" / "setups_v23.json"
PROGRAMMES = BASE / "config" / "v23_programmi_binance.json"
DOC = BASE / "docs" / "PREREGISTRAZIONE_v23.md"
RESULTS = BASE / "config" / "validation_v23_storico.json"
REPORT = BASE / "docs" / "V23_STORICO.md"
API = "https://api.bybit.com"
FIRST, LAST = pd.Timestamp("2021-01-01", tz="UTC"), pd.Timestamp("2026-10-31", tz="UTC")
H5_FIRST = pd.Timestamp("2023-04-01", tz="UTC")
BAD_TYPES = {"stock", "ETF", "commodity", "forex"}
DAY_MS = 86_400_000
CACHE = ""  # a fresh sub-folder at each forward look, so nothing old is reused


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def check_frozen():
    doc = DOC.read_text()
    if sha(CONFIG) not in doc or sha(PROGRAMMES) not in doc:
        raise SystemExit("gli SHA della configurazione non sono nella pre-registrazione: niente test")


def data_dir():
    p = Path(os.environ.get("BZD_DATA", BASE / "data")) / "v23"
    p.mkdir(parents=True, exist_ok=True)
    return p


def fetch(url, cache):
    p = data_dir() / CACHE / cache
    if p.exists():
        return p.read_bytes()
    safe = urllib.parse.quote(url, safe=":/?&=%")
    for k in range(6):
        try:
            raw = urllib.request.urlopen(urllib.request.Request(safe, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()
            break
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as e:
            if k == 5 or (isinstance(e, urllib.error.HTTPError) and e.code not in (403, 429, 500, 502, 503)):
                raise
            time.sleep(10 * (k + 1))
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(raw)
    time.sleep(0.12)
    return raw


def api(path, cache, **q):
    x = json.loads(fetch(f"{API}{path}?" + urllib.parse.urlencode(q), cache))
    if x.get("retCode") != 0:
        return []
    return x["result"].get("list", [])


def coin_key(sym):
    return re.sub(r"^10+(?=[A-Z])", "", sym[:-4] if sym.endswith("USDT") else sym)


def excluded_now():
    out, cur, page = set(), "", 0
    while True:
        raw = json.loads(fetch(f"{API}/v5/market/instruments-info?category=linear&limit=1000" + (f"&cursor={cur}" if cur else ""), f"instruments_{page}.json"))["result"]
        out |= {x["symbol"] for x in raw["list"] if x.get("contractType") != "LinearPerpetual" or x.get("symbolType") in BAD_TYPES}
        cur, page = raw.get("nextPageCursor"), page + 1
        if not cur:
            return out


def universe():
    html = fetch("https://public.bybit.com/trading/", "trading_list.html").decode()
    syms = sorted({m for m in re.findall(r'href="([^"/]+)/"', html) if m.endswith("USDT")})
    bad = excluded_now() | {"BTCUSDT"}
    return [s for s in syms if s not in bad and s[:-4] not in v22.STABLE]


def first_days(sym, n=60):
    """The first n daily candles' opens (Bybit returns the earliest candles after `start`, newest first)."""
    x = api("/v5/market/kline", f"k/{sym}_first.json", category="linear", symbol=sym, interval="D", start=1577836800000, limit=n)
    return pd.Series({pd.Timestamp(int(c[0]), unit="ms", tz="UTC"): float(c[1]) for c in x}, dtype=float).sort_index() if x else pd.Series(dtype=float, index=pd.DatetimeIndex([], tz="UTC"))


def btc_opens(first=FIRST, last=LAST):
    out, s = {}, int(first.timestamp() * 1000) - 5 * DAY_MS
    end = int((last + pd.Timedelta(days=40)).timestamp() * 1000)
    while s < end:
        x = api("/v5/market/kline", f"k/BTCUSDT_{s}.json", category="linear", symbol="BTCUSDT", interval="D", start=s, limit=1000)
        if not x:
            break
        out.update({pd.Timestamp(int(c[0]), unit="ms", tz="UTC"): float(c[1]) for c in x})
        s = max(int(c[0]) for c in x) + DAY_MS
    return pd.Series(out, dtype=float).sort_index()


def funding(sym, start, end):
    """Funding settlements in [start, end], paging backwards from end."""
    rows, e, s = {}, int(end.timestamp() * 1000), int(start.timestamp() * 1000)
    while e >= s:
        x = api("/v5/market/funding/history", f"f/{sym}_{s}_{e}.json", category="linear", symbol=sym, startTime=s, endTime=e, limit=200)
        if not x:
            break
        rows.update({int(r["fundingRateTimestamp"]): float(r["fundingRate"]) for r in x})
        if len(x) < 200:
            break
        e = min(int(r["fundingRateTimestamp"]) for r in x) - 1
    return pd.Series({pd.Timestamp(t, unit="ms", tz="UTC"): f for t, f in rows.items()}, dtype=float).sort_index() if rows else pd.Series(dtype=float, index=pd.DatetimeIndex([], tz="UTC"))


def btc_funding(first=FIRST, last=LAST):
    return funding("BTCUSDT", first - pd.Timedelta(days=5), last + pd.Timedelta(days=40))


def bybit_events(log=print, first=FIRST, last=LAST):
    syms = universe()
    log(f"{len(syms)} simboli Bybit", flush=True)
    btc, f_btc = btc_opens(first, last), btc_funding(first, last)
    ev = []
    for k, s in enumerate(syms):
        o = first_days(s)
        if o.empty or not (first <= o.index[0] <= last):
            continue
        listed = o.index[0]
        f = funding(s, listed, listed + pd.Timedelta(days=2 + 31))
        e = v22.event(s, o, btc, f, f_btc, first, last)
        if e:
            entry = listed + pd.Timedelta(days=2)
            e["key"] = coin_key(s)
            e["pump"] = float(o[entry] / o.iloc[0] - 1)
            e["early_funding"] = float(f[(f.index >= listed) & (f.index <= entry)].sum())
            ev.append(e)
        if k % 100 == 0:
            log(f"{k}/{len(syms)}", flush=True)
    return pd.DataFrame(ev), len(syms)


def binance_events(log=print):
    """v22's events again, from v22's cache (same rule and data)."""
    syms = v22.universe()
    btc = v22.opens("BTCUSDT", [m for m in v22.months_of("BTCUSDT", "klines") if m >= "2020-12"])
    f_btc = v22.funding("BTCUSDT", [m for m in v22.months_of("BTCUSDT", "fundingRate") if m >= "2020-12"])
    listed, ev = {}, []
    for s in syms:
        km = v22.months_of(s, "klines")
        if not km:
            continue
        o = v22.opens(s, [m for m in v22.next_months(km[0]) if m in km])
        if o.empty:
            continue
        listed.setdefault(coin_key(s), []).append(o.index[0])
        if not ("2021-01" <= km[0] <= "2026-10"):
            continue
        fm = set(v22.months_of(s, "fundingRate"))
        e = v22.event(s, o, btc, v22.funding(s, [m for m in v22.next_months(km[0]) if m in fm]), f_btc, FIRST, LAST)
        if e:
            e["key"] = coin_key(s)
            ev.append(e)
    return pd.DataFrame(ev), listed


def on_binance(row, listed):
    t = pd.Timestamp(row.listed, tz="UTC")
    return any(abs((d - t).days) <= 30 for d in listed.get(row.key, []))


def by_month(d):
    m = d.groupby("month").total.mean()
    t, p = one_sided(m) if len(m) > 2 else (float("nan"), 1.0)
    return {"events": int(len(d)), "months": int(len(m)), "mean_month": float(m.mean()) if len(m) else None, "mean_event": float(d.total.mean()) if len(d) else None,
            "median_event": float(d.total.median()) if len(d) else None, "share_profit": float((d.total > 0).mean()) if len(d) else None,
            "t": float(t), "p": float(p), "informative": len(m) >= 12}


def split(a, b):
    """a minus b, Welch, one-sided (H1: a > b)."""
    t, p2 = stats.ttest_ind(a.total, b.total, equal_var=False)
    p = float(p2 / 2 if t > 0 else 1 - p2 / 2)
    return {"n_a": int(len(a)), "n_b": int(len(b)), "mean_a": float(a.total.mean()), "mean_b": float(b.total.mean()), "diff": float(a.total.mean() - b.total.mean()),
            "liq_a": int((a.total <= -0.999).sum()), "liq_b": int((b.total <= -0.999).sum()), "share_profit_a": float((a.total > 0).mean()), "share_profit_b": float((b.total > 0).mean()),
            "t": float(t), "p": p, "informative": min(len(a), len(b)) >= 20}


def halves(d, col):
    med = d[col].median()
    return d[d[col] > med], d[d[col] <= med]


def storico(confirm=False, log=print):
    cfg = json.loads(CONFIG.read_text())
    check_frozen()
    if RESULTS.exists():
        raise SystemExit("v23 è già stato eseguito: si fa una volta sola")
    if not confirm:
        raise SystemExit("aggiungi --confirm: il test si fa una volta sola")
    d, nsym = bybit_events(log)
    bn, bn_listed = binance_events(log)
    d["on_binance"] = d.apply(lambda r: on_binance(r, bn_listed), axis=1)
    prog = {t["ticker"] for t in json.loads(PROGRAMMES.read_text())["tokens"]}
    b5 = bn[pd.to_datetime(bn.listed, utc=True) >= H5_FIRST]
    is_prog = b5.key.isin(prog)
    res = {"config_sha256": sha(CONFIG), "run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "bybit_symbols": nsym,
           "H1": by_month(d), "H2": by_month(d[~d.on_binance]), "H3": split(*halves(d, "pump")), "H4": split(*halves(d, "early_funding")),
           "H5": split(b5[is_prog], b5[~is_prog])}
    for h in ("H1", "H2", "H3", "H4", "H5"):
        res[h]["name"] = cfg[h]["name"]
    keep = holm({h: res[h]["p"] for h in ("H1", "H2", "H3", "H4", "H5")})
    for h in keep:
        res[h]["outcome"] = "non informativa" if not res[h]["informative"] else ("supportata" if keep[h] else "non supportata")
    res["H1"].update({"liquidations": int((d.total <= -0.999).sum()), "mean_without_best10": float(d.nsmallest(max(len(d) - 10, 1), "total").total.mean()),
                      "by_year": {str(y): {"events": int(len(g)), "mean": float(g.total.mean())} for y, g in d.groupby(d.listed.str[:4])}})
    res["overlap_share"] = float(d.on_binance.mean())
    res["pump_median"], res["early_funding_median"] = float(d.pump.median()), float(d.early_funding.median())
    res["programme_matched"] = sorted(set(b5[is_prog].key))
    RESULTS.write_text(json.dumps(res, indent=1, ensure_ascii=False))
    REPORT.write_text(report(res))
    return res


# ---- forward test on Bybit (amendment in docs/PREREGISTRAZIONE_v23.md)

FWD_CONFIG = BASE / "config" / "setups_v23_futuro.json"
FWD_START = pd.Timestamp("2026-12-10", tz="UTC")


def fwd_results(look):
    return BASE / "config" / f"validation_v23_futuro_{look}.json"


def check_frozen_fwd():
    if sha(FWD_CONFIG) not in DOC.read_text():
        raise SystemExit("lo SHA della prova sui dati futuri non è nella pre-registrazione: niente test")


def stato(now=None):
    """Only how many coin perpetuals Bybit listed since the start; never prices."""
    now = now or pd.Timestamp.now(tz="UTC")
    if now < FWD_START:
        return {"inizio": str(FWD_START.date()), "listings": 0}
    n, cur = 0, ""
    while True:
        u = f"{API}/v5/market/instruments-info?category=linear&limit=1000" + (f"&cursor={cur}" if cur else "")
        x = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read())["result"]
        n += sum(1 for a in x["list"] if a.get("contractType") == "LinearPerpetual" and a.get("symbolType") not in BAD_TYPES
                 and a["symbol"].endswith("USDT") and int(a.get("launchTime", 0)) >= FWD_START.timestamp() * 1000)
        cur = x.get("nextPageCursor")
        if not cur:
            break
    return {"inizio": str(FWD_START.date()), "listings": n, "sguardi": {k: v[0] for k, v in v22.LOOKS.items() if not fwd_results(k).exists()}}


def giudizio(confirm=False, log=print):
    global CACHE
    check_frozen_fwd()
    first_done = fwd_results("first").exists()
    if fwd_results("final").exists() or (first_done and json.loads(fwd_results("first").read_text())["outcome"] == "supportata"):
        raise SystemExit("la prova v23 è già stata giudicata")
    look = "final" if first_done else "first"
    on, until, alpha = v22.LOOKS[look]  # same looks as v22's forward test
    if pd.Timestamp.now(tz="UTC") < pd.Timestamp(on, tz="UTC"):
        raise SystemExit(f"lo sguardo «{look}» si fa dal {on}")
    if not confirm:
        raise SystemExit("aggiungi --confirm: ogni sguardo si fa una volta sola")
    CACHE = f"futuro_{look}"
    d, _ = bybit_events(log, FWD_START, pd.Timestamp(until, tz="UTC"))
    w, t, p = v22.week_summary(d) if len(d) else (pd.Series(dtype=float), float("nan"), 1.0)
    outcome = "non informativa" if len(w) < v22.MIN_WEEKS else ("supportata" if p <= alpha else ("non supportata" if look == "final" else "non ancora: si aspetta lo sguardo finale"))
    res = {"config_sha256": sha(FWD_CONFIG), "run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "look": look, "alpha": alpha,
           "listings_until": until, "events": int(len(d)), "weeks": int(len(w)), "mean_week": float(w.mean()) if len(w) else None, "t": t, "p": p, "outcome": outcome}
    if len(d):
        res.update({"mean_event": float(d.total.mean()), "median_event": float(d.total.median()), "share_profit": float((d.total > 0).mean()),
                    "liquidations": int((d.total <= -0.999).sum()), "mean_without_best10": float(d.nsmallest(max(len(d) - 10, 1), "total").total.mean())})
    fwd_results(look).write_text(json.dumps(res, indent=1, ensure_ascii=False))
    return res


def pct(x, d=1):
    return "–" if x is None or x != x else f"{100 * x:+.{d}f}%".replace(".", ",").replace("-", "−")


def num(x, d=2):
    return f"{x:+.{d}f}".replace(".", ",").replace("-", "−")


def report(r):
    L = ["# v23: le monete appena quotate su Bybit, e quali scendono di più", "",
         f"Eseguito una volta sola il {r['run_at'][:10]} con `python -m bzd.v23 storico --confirm`, sulla configurazione `config/setups_v23.json` (SHA-256 `{r['config_sha256']}`) fissata prima in `docs/PREREGISTRAZIONE_v23.md`. Holm su cinque ipotesi, alpha 0,05.", "",
         "Regola (la stessa di v19 e v22): due giorni dopo la quotazione short sulla moneta nuova e long su BTC con lo stesso importo, per 30 giorni; funding incassato e pagato, costi 0,2%.", "",
         "| | Quotazioni | Mesi | Media a operazione | In utile | t | p | Esito |", "|---|---:|---:|---:|---:|---:|---:|---|"]
    for h in ("H1", "H2"):
        x = r[h]
        L.append(f"| {h} {x['name']} | {x['events']} | {x['months']} | {pct(x['mean_event'])} | {100 * (x['share_profit'] or 0):.0f}% | {num(x['t'])} | {x['p']:.3f} | {x['outcome']} |".replace("| 0.", "| 0,").replace("| 1.", "| 1,"))
    L += ["", "| | Gruppo A | Gruppo B | Media A | Media B | Differenza | Liquidate A / B | t | p | Esito |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
    names = {"H3": ("salite di più", "le altre"), "H4": ("funding più alto", "le altre"), "H5": ("programmi Binance", "le altre")}
    for h in ("H3", "H4", "H5"):
        x = r[h]
        L.append(f"| {h} {x['name']} | {x['n_a']} {names[h][0]} | {x['n_b']} {names[h][1]} | {pct(x['mean_a'])} | {pct(x['mean_b'])} | {pct(x['diff'])} | {x['liq_a']} / {x['liq_b']} | {num(x['t'])} | {x['p']:.3f} | {x['outcome']} |".replace("| 0.", "| 0,").replace("| 1.", "| 1,"))
    A = r["H1"]
    L += ["", f"Bybit: liquidate {A['liquidations']}; senza le 10 migliori {pct(A['mean_without_best10'])}. Monete quotate anche su Binance entro 30 giorni: {100 * r['overlap_share']:.0f}%. "
          f"Salita mediana dei primi due giorni {pct(r['pump_median'])}; funding mediano dei primi due giorni {pct(r['early_funding_median'], 2)}.", "",
          "| Anno (Bybit) | Quotazioni | Media |", "|---|---:|---:|"]
    L += [f"| {y} | {v['events']} | {pct(v['mean'])} |" for y, v in A["by_year"].items()]
    return "\n".join(L) + "\n"


def main(argv):
    cmd = argv[0] if argv else ""
    if cmd == "storico":
        r = storico("--confirm" in argv)
        print(json.dumps({k: v for k, v in r.items() if k != "programme_matched"}, indent=1, ensure_ascii=False, default=str))
        return 0
    if cmd == "stato":
        print(json.dumps(stato(), indent=1, ensure_ascii=False))
        return 0
    if cmd == "giudizio":
        print(json.dumps(giudizio("--confirm" in argv), indent=1, ensure_ascii=False))
        return 0
    if cmd == "resoconto":
        REPORT.write_text(report(json.loads(RESULTS.read_text())))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
