"""Pre-registration v17 (docs/PREREGISTRAZIONE_v17.md): three known risk premia, on data not looked at before.

    python -m bzd.v17 storico --confirm     H1 G10 currency carry, H2 index put writing, H3 crypto futures basis; once

Rules in config/setups_v17.json, whose SHA-256 is written in the pre-registration. Raw downloads are cached in data/v17.
"""
import calendar, hashlib, io, json, os, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from .history import root as hist_root
from .recorder import BASE

CONFIG = BASE / "config" / "setups_v17.json"
DOC = BASE / "docs" / "PREREGISTRAZIONE_v17.md"
RESULTS = BASE / "config" / "validation_v17_storico.json"
REPORT = BASE / "docs" / "V17_STORICO.md"
LEV = 1.25
UA = {"User-Agent": "Mozilla/5.0"}

# currency -> (FRED FX series, True if quoted as USD per unit, OECD country code)
FX = {"AUD": ("DEXUSAL", True, "AU"), "CAD": ("DEXCAUS", False, "CA"), "JPY": ("DEXJPUS", False, "JP"), "GBP": ("DEXUSUK", True, "GB"),
      "CHF": ("DEXSZUS", False, "CH"), "NZD": ("DEXUSNZ", True, "NZ"), "NOK": ("DEXNOUS", False, "NO"), "SEK": ("DEXSDUS", False, "SE"),
      "EUR": ("DEXUSEU", True, "EZ"), "USD": (None, True, "US")}


def load_config():
    return json.loads(CONFIG.read_text())


def config_hash():
    return hashlib.sha256(CONFIG.read_bytes()).hexdigest()


def check_frozen():
    if config_hash() not in DOC.read_text():
        raise SystemExit("lo SHA della configurazione non è nella pre-registrazione: niente test")


def data_dir():
    p = Path(os.environ.get("BZD_DATA", BASE / "data")) / "v17"
    p.mkdir(parents=True, exist_ok=True)
    return p


def cached(name, url, headers=UA, body=None):
    p = data_dir() / name
    if not p.exists():
        req = urllib.request.Request(url, body, headers)
        for k in range(5):
            try:
                p.write_bytes(urllib.request.urlopen(req, timeout=90).read())
                break
            except urllib.error.HTTPError as e:
                if e.code not in (429, 500, 502, 503) or k == 4:
                    raise
                time.sleep(5 * (k + 1))
            except (TimeoutError, urllib.error.URLError):
                if k == 4:
                    raise
                time.sleep(5 * (k + 1))
        time.sleep(0.3)
    return p.read_bytes()


def fred(sid):
    d = pd.read_csv(io.BytesIO(cached(f"fred_{sid}.csv", f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}", {"User-Agent": "Python-urllib/3"})))
    d.columns = ["t", "v"]
    return pd.Series(pd.to_numeric(d.v, errors="coerce").values, index=pd.to_datetime(d.t)).dropna()


def yahoo_daily(sym):
    raw = cached(f"yahoo_{sym.strip('^')}.json", f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?interval=1d&period1=631152000&period2={int(time.time())}")
    r = json.loads(raw)["chart"]["result"][0]
    q = r["indicators"].get("adjclose", [{}])[0].get("adjclose") or r["indicators"]["quote"][0]["close"]
    return pd.Series(q, index=pd.to_datetime(r["timestamp"], unit="s").normalize(), dtype=float).dropna()


def tbill():
    d = pd.read_csv(hist_root() / "macro" / "DTB3.csv.gz")
    d.columns = ["t", "v"]
    return pd.Series(pd.to_numeric(d.v, errors="coerce").values, index=pd.to_datetime(d.t)).dropna() / 100


def one_sided(x):
    x = np.asarray(x, float)
    t = stats.ttest_1samp(x, 0).statistic
    return float(t), float(stats.t.sf(t, len(x) - 1))


def holm(ps, alpha=0.05):
    order = sorted(ps, key=ps.get)
    out, stop = {}, False
    for i, k in enumerate(order):
        stop = stop or ps[k] > alpha / (len(order) - i)
        out[k] = not stop
    return out


# ---- H1 currency carry

def fx_month_end():
    cols = {}
    for c, (sid, direct, _) in FX.items():
        if sid:
            s = fred(sid)
            cols[c] = (s if direct else 1 / s).resample("ME").last()
    return pd.DataFrame(cols)


def rates_known():
    """Rate known at the end of month m: the OECD value for month m-2, forward-filled up to 12 months; percent."""
    cols = {c: fred(f"IR3TIB01{cc}M156N") for c, (_, _, cc) in FX.items()}
    r = pd.DataFrame(cols)
    r.index = r.index.to_period("M")
    full = pd.period_range(r.index.min(), pd.Period("2026-12", "M"), freq="M")
    r = r.reindex(full).ffill(limit=12)
    r = r.shift(2)
    r.index = r.index.to_timestamp(how="end").normalize()
    return r


def carry_returns(fx, rates, cost=0.0002, k=3):
    """Monthly long-short returns, indexed by the month they are earned in."""
    out = {}
    months = fx.index
    for m0, m1 in zip(months, months[1:]):
        r = rates.loc[m0] if m0 in rates.index else None
        if r is None or np.isnan(r.get("USD", np.nan)):
            continue
        r = r.dropna()
        ret = {}
        for c in r.index:
            if c == "USD":
                ret[c] = 0.0
            elif c in fx and not np.isnan(fx.at[m0, c]) and not np.isnan(fx.at[m1, c]):
                ret[c] = fx.at[m1, c] / fx.at[m0, c] - 1 + (r[c] - r["USD"]) / 100 / 12
        avail = [c for c in ret if c in r.index]
        if len(avail) < 2 * k:
            continue
        ranked = sorted(avail, key=lambda c: r[c])
        out[m1] = np.mean([ret[c] for c in ranked[-k:]]) - np.mean([ret[c] for c in ranked[:k]]) - cost
    return pd.Series(out)


def h1(cfg):
    s = carry_returns(fx_month_end(), rates_known())
    main = s["2010-01":"2026-11"]
    t, p = one_sided(main)
    old = s["1999-01":"2009-12"]
    return {"name": cfg["H1"]["name"], "months": int(len(main)), "mean": float(main.mean()), "year": float(main.mean() * 12),
            "vol_year": float(main.std() * np.sqrt(12)), "worst": float(main.min()), "share_up": float((main > 0).mean()), "t": t, "p": p,
            "before_2010": {"months": int(len(old)), "year": float(old.mean() * 12), "t": one_sided(old)[0] if len(old) > 2 else None},
            "by_year": {str(y): float(v) for y, v in main.groupby(main.index.year).sum().items()}}


# ---- H2 put writing

def newey_west_alpha(y, x, lags=3):
    X = np.column_stack([np.ones(len(x)), x])
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    e = y - X @ b
    n = len(y)
    S = (X * e[:, None]).T @ (X * e[:, None])
    for L in range(1, lags + 1):
        w = 1 - L / (lags + 1)
        G = (X[L:] * e[L:, None]).T @ (X[:-L] * e[:-L, None])
        S += w * (G + G.T)
    XtXi = np.linalg.inv(X.T @ X)
    V = XtXi @ S @ XtXi
    t = b[0] / np.sqrt(V[0, 0])
    return float(b[0]), float(b[1]), float(t), float(stats.t.sf(t, n - 2))


def h2(cfg):
    put = yahoo_daily("^PUT").resample("ME").last().pct_change()
    spy = yahoo_daily("SPY").resample("ME").last().pct_change()
    rf = (tbill().resample("ME").mean() / 12)
    d = pd.DataFrame({"put": put, "spy": spy, "rf": rf}).dropna()["2010-01":"2026-11"]
    a, beta, t, p = newey_west_alpha((d.put - d.rf).values, (d.spy - d.rf).values)
    yr = d.groupby(d.index.year)[["put", "spy"]].apply(lambda g: (1 + g).prod() - 1)
    return {"name": cfg["H2"]["name"], "months": int(len(d)), "alpha_month": a, "alpha_year": a * 12, "beta": beta, "t": t, "p": p,
            "put_year": float((1 + d.put).prod() ** (12 / len(d)) - 1), "spy_year": float((1 + d.spy).prod() ** (12 / len(d)) - 1),
            "put_vol": float(d.put.std() * np.sqrt(12)), "spy_vol": float(d.spy.std() * np.sqrt(12)),
            "put_worst": float(d.put.min()), "spy_worst": float(d.spy.min()),
            "by_year": {str(y): {"put": float(r.put), "spy": float(r.spy)} for y, r in yr.iterrows()}}


# ---- H3 crypto futures basis

MON = ["", "JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]


def last_friday(y, m):
    d = max(w[calendar.FRIDAY] for w in calendar.monthcalendar(y, m))
    return pd.Timestamp(y, m, d, 8, tz="UTC")


def quarters(first="2019-06", last="2026-09"):
    out = []
    for p in pd.period_range(first, last, freq="Q"):
        y, m = p.year, p.quarter * 3
        py, pm = (y, m - 3) if m > 3 else (y - 1, 12)
        out.append((last_friday(y, m), last_friday(py, pm)))
    return out


def deribit_hours(name, start, end):
    url = (f"https://www.deribit.com/api/v2/public/get_tradingview_chart_data?instrument_name={name}"
           f"&start_timestamp={int(start.timestamp() * 1000)}&end_timestamp={int(end.timestamp() * 1000)}&resolution=60")
    r = json.loads(cached(f"deribit_{name}_{int(start.timestamp())}.json", url))["result"]
    if r.get("status") != "ok":
        return pd.DataFrame()
    return pd.DataFrame({"close": r["close"], "volume": r["volume"]}, index=pd.to_datetime(r["ticks"], unit="ms", utc=True))


def binance_spot_close(coin, open_time):
    ms = int(open_time.timestamp() * 1000)
    x = json.loads(cached(f"binance_{coin}_{ms}.json", f"https://api.binance.com/api/v3/klines?symbol={coin}USDT&interval=1h&startTime={ms}&limit=1"))
    return float(x[0][4]) if x and x[0][0] == ms else None


def h3(cfg):
    tb = tbill()
    rows = []
    for expiry, prev in quarters():
        entry = prev + pd.Timedelta(days=1)
        for coin in cfg["H3"]["coins"]:
            name = f"{coin}-{expiry.day}{MON[expiry.month]}{expiry.strftime('%y')}"
            h = deribit_hours(name, entry - pd.Timedelta(hours=24), entry)
            bar = entry - pd.Timedelta(hours=1)
            spot = binance_spot_close(coin, bar)
            if h.empty or bar not in h.index or not spot or h.volume.sum() <= 0:
                rows.append({"expiry": str(expiry.date()), "coin": coin, "skipped": True})
                continue
            fut = float(h.close[bar])
            days = (expiry - entry).total_seconds() / 86400
            rf = float(tb[:entry.tz_localize(None).normalize() - pd.Timedelta(days=1)].iloc[-1]) * days / 365
            ret = (fut / spot - 1) / LEV - 0.0015 / LEV
            rows.append({"expiry": str(expiry.date()), "coin": coin, "skipped": False, "future": fut, "spot": spot, "days": days,
                         "basis_year": (fut / spot - 1) * 365 / days, "return": ret, "tbill": rf, "excess": ret - rf})
    d = pd.DataFrame([r for r in rows if not r["skipped"]])
    q = d.groupby("expiry")[["return", "tbill", "excess"]].mean()
    t, p = one_sided(q.excess)
    years = q.index.size / 4
    return {"name": cfg["H3"]["name"], "quarters": int(len(q)), "mean_quarter": float(q.excess.mean()), "year": float(q.excess.sum() / years),
            "return_year": float(q["return"].sum() / years), "tbill_year": float(q.tbill.sum() / years), "worst": float(q.excess.min()),
            "share_up": float((q.excess > 0).mean()), "t": t, "p": p, "skipped": [f"{r['coin']} {r['expiry']}" for r in rows if r["skipped"]],
            "rows": [{k: r[k] for k in ("expiry", "coin", "basis_year", "excess")} for r in rows if not r["skipped"]]}


def storico(confirm=False):
    cfg = load_config()
    check_frozen()
    if RESULTS.exists():
        raise SystemExit("v17 è già stato eseguito: si fa una volta sola")
    if not confirm:
        raise SystemExit("aggiungi --confirm: il test si fa una volta sola")
    res = {"config_sha256": config_hash(), "run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "H1": h1(cfg), "H2": h2(cfg), "H3": h3(cfg)}
    keep = holm({k: res[k]["p"] for k in ("H1", "H2", "H3")})
    for k in ("H1", "H2", "H3"):
        res[k]["outcome"] = "supportata" if keep[k] else "non supportata"
    RESULTS.write_text(json.dumps(res, indent=1, ensure_ascii=False))
    REPORT.write_text(report(res))
    return res


# ---- report

def pct(x, d=2):
    return "–" if x is None or x != x else f"{100 * x:+.{d}f}%".replace(".", ",").replace("-", "−")


def num(x):
    return "–" if x is None or x != x else f"{x:+.2f}".replace(".", ",").replace("-", "−")


def pv(p):
    return f"{p:.3f}".replace(".", ",")


def report(res):
    A, B, C = res["H1"], res["H2"], res["H3"]
    L = ["# v17: tre premi al rischio conosciuti", "",
         f"Eseguito una volta sola il {res['run_at'][:10]} con `python -m bzd.v17 storico --confirm`, sulla configurazione `config/setups_v17.json` (SHA-256 `{res['config_sha256']}`) fissata prima in `docs/PREREGISTRAZIONE_v17.md`. Holm su tre ipotesi, alpha 0,05.", "",
         "| | Periodo | Misura | All'anno | t | p | Esito |", "|---|---|---|---:|---:|---:|---|",
         f"| H1 {A['name']} | {A['months']} mesi dal 2010 | rendimento long-short | {pct(A['year'])} | {num(A['t'])} | {pv(A['p'])} | {A['outcome']} |",
         f"| H2 {B['name']} | {B['months']} mesi dal 2010 | alpha contro SPY (beta {str(round(B['beta'], 2)).replace('.', ',')}) | {pct(B['alpha_year'])} | {num(B['t'])} | {pv(B['p'])} | {B['outcome']} |",
         f"| H3 {C['name']} | {C['quarters']} trimestri dal 2019 | sopra i T-bill | {pct(C['year'])} | {num(C['t'])} | {pv(C['p'])} | {C['outcome']} |", "",
         "## H1, carry delle valute", "",
         f"Long sulle 3 valute G10 con il tasso più alto, short sulle 3 con il più basso, ogni mese. Dal 2010: {pct(A['year'])} l'anno, volatilità {pct(A['vol_year'], 1)}, mese peggiore {pct(A['worst'])}, mesi positivi {100 * A['share_up']:.0f}%. "
         f"Prima, 1999–2009 (solo descrittivo): {pct(A['before_2010']['year'])} l'anno su {A['before_2010']['months']} mesi.", "",
         "| Anno | " + " | ".join(A["by_year"]) + " |", "|---|" + "---:|" * len(A["by_year"]),
         "| Rendimento | " + " | ".join(pct(v, 1) for v in A["by_year"].values()) + " |", "",
         "## H2, vendere put sull'S&P 500", "",
         f"Indice Cboe PUT contro SPY: PUT {pct(B['put_year'])} l'anno con volatilità {pct(B['put_vol'], 1)} (mese peggiore {pct(B['put_worst'])}); SPY {pct(B['spy_year'])} con {pct(B['spy_vol'], 1)} (mese peggiore {pct(B['spy_worst'])}). "
         f"L'alpha è quanto PUT rende in più di quello che spiegherebbe la sua esposizione al mercato (beta {str(round(B['beta'], 2)).replace('.', ',')}).", "",
         "## H3, base dei future trimestrali cripto", "",
         f"Comprare BTC o ETH e vendere il future trimestrale di Deribit, fino alla scadenza: {pct(C['return_year'])} l'anno sul capitale contro {pct(C['tbill_year'])} dei T-bill; trimestre peggiore sopra i T-bill {pct(C['worst'])}, trimestri sopra i T-bill {100 * C['share_up']:.0f}%.", "",
         "| Scadenza | Moneta | Base all'anno | Sopra i T-bill nel trimestre |", "|---|---|---:|---:|"]
    L += [f"| {r['expiry']} | {r['coin']} | {pct(r['basis_year'], 1)} | {pct(r['excess'])} |" for r in C["rows"]]
    if C["skipped"]:
        L += ["", "Saltati per prezzi mancanti: " + ", ".join(C["skipped"]) + "."]
    return "\n".join(L) + "\n"


def main(argv):
    cmd = argv[0] if argv else ""
    if cmd == "storico":
        r = storico("--confirm" in argv)
        print(json.dumps({k: {kk: vv for kk, vv in r[k].items() if kk not in ("rows", "by_year")} for k in ("H1", "H2", "H3")}, indent=1, ensure_ascii=False))
        return 0
    if cmd == "resoconto":
        REPORT.write_text(report(json.loads(RESULTS.read_text())))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
