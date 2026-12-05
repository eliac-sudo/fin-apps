"""Pre-registration v11 (docs/PREREGISTRAZIONE_v11.md): copying the stock purchases of US House members once they are public.

    python -m bzd.v11 prezzi               free: daily prices of every ticker bought, from Yahoo, cached
    python -m bzd.v11 conta                free: how many purchase events, members and tickers. No returns
    python -m bzd.v11 storico --confirm    the test, once

Trades come from bzd/congress.py (the Clerk's electronic reports). An event is bought at the close of the first trading day
after the report was filed, the first day anyone could copy it, and held 126 trading days; it is measured against SPY over
the same days. Rules in config/setups_v11.json, whose SHA-256 is written in the pre-registration before the first run.
"""
import gzip, hashlib, io, json, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timezone

import numpy as np
import pandas as pd
from scipy import stats

from . import congress as Q
from . import events as E
from .history import safe
from .recorder import BASE

CONFIG = BASE / "config" / "setups_v11.json"
DOC = BASE / "docs" / "PREREGISTRAZIONE_v11.md"
RESULTS = BASE / "config" / "validation_v11_storico.json"
REPORT = BASE / "docs" / "V11_STORICO.md"
HORIZONS = (21, 63, 126)


def load_config():
    return json.loads(CONFIG.read_text())


def config_hash():
    return hashlib.sha256(CONFIG.read_bytes()).hexdigest()


# ---- data

def trades():
    return pd.read_csv(Q.root() / "trades.csv", dtype={"doc_id": str, "ticker": str, "type": str, "description": str}, keep_default_na=False)


def purchases(df):
    """Purchases of stocks, and calls bought counted as the underlying. One event per member, ticker and filing date."""
    t = df.copy()
    is_stock = t["type"].isin(["ST", ""])
    is_call = (t["type"] == "OP") & t["description"].str.upper().str.contains("CALL")
    t = t[(t.tx == "P") & (is_stock | is_call) & t.ticker.str.fullmatch(r"[A-Z][A-Z0-9.\-]{0,5}")]
    t = t.assign(member=t["first"].str.strip() + " " + t["last"].str.strip(), call=is_call[t.index])
    return t.sort_values(["filed", "doc_id"]).drop_duplicates(["member", "ticker", "filed"]).reset_index(drop=True)


def price_dir():
    p = Q.root() / "prices"
    p.mkdir(exist_ok=True)
    return p


def fetch_prices(tickers, log=print, gap=.4):
    """Daily adjusted closes from Yahoo, one file per ticker; a ticker Yahoo doesn't know (often delisted) is remembered as missing."""
    miss_p = price_dir() / "_missing.json"
    missing = set(json.loads(miss_p.read_text())) if miss_p.exists() else set()
    todo = [t for t in sorted(set(tickers)) if t not in missing and not (price_dir() / f"{t}.csv.gz").exists()]
    log(f"{len(todo)} ticker da scaricare", flush=True)
    for k, t in enumerate(todo):
        u = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(t.replace('.', '-'))}?interval=1d&period1=1356998400&period2={int(time.time())}"
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=30) as r:
                res = json.load(r)["chart"]["result"][0]
            close = res["indicators"]["adjclose"][0]["adjclose"]
            d = pd.DataFrame({"date": pd.to_datetime(res["timestamp"], unit="s").strftime("%Y-%m-%d"), "close": close}).dropna()
            if len(d) < 30:
                raise ValueError("pochi dati")
            with gzip.open(price_dir() / f"{t}.csv.gz", "wt") as f:
                d.to_csv(f, index=False)
        except (urllib.error.URLError, KeyError, TypeError, ValueError, IndexError):
            missing.add(t)
        if k % 200 == 0:
            log(f"{k}/{len(todo)}", flush=True)
            miss_p.write_text(json.dumps(sorted(missing)))
        time.sleep(gap)
    miss_p.write_text(json.dumps(sorted(missing)))


def spy():
    d = E.daily(E.read("tradfi", safe("SPY")))
    s = d.adjclose.copy()
    s.index = s.index.tz_localize(None).normalize()
    return s


def stock(t):
    p = price_dir() / f"{t}.csv.gz"
    if not p.exists():
        return None
    d = pd.read_csv(p)
    return pd.Series(d.close.values, index=pd.to_datetime(d.date))


# ---- events with returns

def measure(ev, cfg, get=stock, bench=None):
    """Adds entry date and the excess returns over SPY at each horizon (net of costs). Events without prices are flagged, not dropped."""
    bench = spy() if bench is None else bench
    days = bench.index
    cost = 0.001
    rows = []
    cache = {}
    for r in ev.itertuples():
        i0 = int(days.searchsorted(pd.Timestamp(r.filed), side="right"))
        out = {"entry": days[i0].strftime("%Y-%m-%d") if i0 < len(days) else None}
        if r.ticker not in cache:
            s = get(r.ticker)
            cache[r.ticker] = None if s is None else s.reindex(days, method="ffill", limit=5)
        s = cache[r.ticker]
        for h in HORIZONS:
            i1 = i0 + h
            ok = s is not None and i1 < len(days) and np.isfinite(s.iloc[i0]) and np.isfinite(s.iloc[i1]) and s.iloc[i0] > 0
            out[f"x{h}"] = float(s.iloc[i1] / s.iloc[i0] - bench.iloc[i1] / bench.iloc[i0] - cost) if ok else np.nan
        # for the yearly ranking: excess from entry to the last trading day of the filing year (known on 1 January)
        ye = int(days.searchsorted(pd.Timestamp(f"{r.filed[:4]}-12-31"), side="right")) - 1
        okye = s is not None and i0 < ye < len(days) and np.isfinite(s.iloc[i0]) and np.isfinite(s.iloc[ye]) and s.iloc[i0] > 0
        out["x_year_end"] = float(s.iloc[ye] / s.iloc[i0] - bench.iloc[ye] / bench.iloc[i0]) if okye else np.nan
        out["priced"] = s is not None
        rows.append(out)
    return pd.concat([ev.reset_index(drop=True), pd.DataFrame(rows)], axis=1)


def top_members(m, year, n=10, min_events=5):
    """The best members of year-1, by the mean excess to year end of their purchases filed that year."""
    prev = m[(m.filed.str[:4] == str(year - 1)) & m.x_year_end.notna()]
    g = prev.groupby("member").x_year_end.agg(["mean", "count"])
    return list(g[g["count"] >= min_events].sort_values("mean", ascending=False).head(n).index)


def is_leader(row, leaders):
    for L in leaders:
        last, a, b = L[0], L[1], L[2]
        if row["last"].strip().lower() == last.lower() and a <= row["filed"] < b and (len(L) < 4 or str(row["state"]).upper() == L[3]):
            return True
    return False


def groups(m, cfg):
    years = sorted({int(y) for y in m.filed.str[:4]})
    tops = {y: set(top_members(m, y)) for y in years if y >= 2015}
    g2 = m.apply(lambda r: r.member in tops.get(int(r.filed[:4]), set()), axis=1)
    g3 = m.apply(lambda r: is_leader(r, cfg["leaders"]), axis=1)
    return {"H1": m, "H2": m[g2], "H3": m[g3]}, tops


def monthly_test(g, col="x126"):
    x = g[g[col].notna()]
    mm = x.groupby(x.filed.str[:7])[col].mean()
    p = float(stats.ttest_1samp(mm.values, 0, alternative="greater").pvalue) if len(mm) > 2 and mm.std() > 0 else None
    return {"events": int(len(x)), "months": int(len(mm)), "mean": float(x[col].mean()) if len(x) else None, "monthly_mean": float(mm.mean()) if len(mm) else None,
            "hit_rate": float((x[col] > 0).mean()) if len(x) else None, "p": p,
            **{f"mean_{h}": (float(g[f"x{h}"].mean()) if g[f"x{h}"].notna().any() else None) for h in HORIZONS},
            "weighted_mean": float(np.average(x[col], weights=x.amount_lo.clip(lower=1))) if len(x) else None,
            "members": int(x.member.nunique())}


def holm(rows, alpha, min_events):
    tested = sorted([(r["p"], k) for k, r in rows.items() if r.get("p") is not None and r["events"] >= min_events])
    m, stop = len(tested), False
    for k, (p, key) in enumerate(tested):
        rows[key]["holm_threshold"] = alpha / (m - k)
        if not stop and p <= alpha / (m - k):
            rows[key]["outcome"] = "supportata"
        else:
            stop = True
            rows[key]["outcome"] = "non supportata"
    for r in rows.values():
        r.setdefault("outcome", "non informativa")
    return rows


def pct(x, d=1):
    return "–" if x is None or x != x else f"{100 * x:+.{d}f}%".replace(".", ",").replace("-", "−")


def report(res, cfg, h):
    R = res["results"]
    L = ["# v11: copiare gli acquisti dei deputati USA, sulla storia", "",
         f"Eseguito una volta sola il {datetime.now(timezone.utc):%d/%m/%Y} con `python -m bzd.v11 storico --confirm`, sulla configurazione `config/setups_v11.json` (SHA-256 `{h}`) fissata prima in `docs/PREREGISTRAZIONE_v11.md`.", "",
         f"Dati: {res['coverage']['reports']} rapporti elettronici della Camera, {res['coverage']['events']} acquisti copiabili di {res['coverage']['members']} deputati; "
         f"{res['coverage']['unpriced']} acquisti ({pct(res['coverage']['unpriced_share'], 0).lstrip('+')}) senza prezzi su Yahoo (spesso titoli tolti dalla borsa) sono fuori.", "",
         "Ogni acquisto è comprato alla chiusura del primo giorno di borsa dopo la pubblicazione del rapporto e tenuto 126 giorni di borsa (circa 6 mesi). Il risultato è la differenza con SPY negli stessi giorni, al netto dello 0,1% di costi.", "",
         "| | Gruppo | Acquisti | Deputati | Medio a 6 mesi rispetto a SPY | Battono SPY | A 1 mese | A 3 mesi | Pesato per importo | p | Esito |", "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
    for k, g in cfg["groups"].items():
        r = R[k]
        L.append(f"| {k} | {g['name']} | {r['events']} | {r['members']} | {pct(r['mean'], 2)} | {pct(r['hit_rate'], 0).lstrip('+')} | {pct(r['mean_21'], 2)} | {pct(r['mean_63'], 2)} | {pct(r['weighted_mean'], 2)} | "
                 f"{'–' if r['p'] is None else f'{r[chr(112)]:.3f}'.replace('.', ',')} | {r['outcome']} |")
    P = res["pelosi"]
    L += ["", "## Nancy Pelosi (descrittivo, tutti gli anni)", "",
          f"{P['events']} acquisti con prezzi, di cui {P['calls']} su opzioni call contate come acquisto del titolo: in media {pct(P['mean'], 2)} rispetto a SPY a 6 mesi, il {pct(P['hit_rate'], 0).lstrip('+')} batte SPY.", "",
          "## I migliori dell'anno prima, anno per anno", ""]
    for y, names in res["tops"].items():
        L.append(f"- {y}: {', '.join(names) if names else 'nessuno con almeno 5 acquisti'}")
    return "\n".join(L) + "\n"


def run(confirm=False, log=print):
    cfg = load_config()
    h = config_hash()
    if h not in DOC.read_text():
        raise SystemExit("lo SHA della configurazione non è nella pre-registrazione: niente test")
    if RESULTS.exists():
        raise SystemExit("v11 è già stato eseguito: si fa una volta sola")
    if not confirm:
        raise SystemExit("aggiungi --confirm: il test si fa una volta sola")
    df = trades()
    m = measure(purchases(df), cfg)
    G, tops = groups(m, cfg)
    rows = holm({k: monthly_test(g) for k, g in G.items()}, cfg["alpha"], cfg["min_events"])
    pel = m[(m["last"].str.strip() == "Pelosi") & m.x126.notna()]
    res = {"config_sha256": h, "run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "results": rows,
           "coverage": {"reports": int(df.doc_id.nunique()), "events": int(len(m)), "members": int(m.member.nunique()), "unpriced": int((~m.priced).sum()),
                        "unpriced_share": float((~m.priced).mean())},
           "pelosi": {"events": int(len(pel)), "calls": int(pel.call.sum()), "mean": float(pel.x126.mean()) if len(pel) else None, "hit_rate": float((pel.x126 > 0).mean()) if len(pel) else None},
           "tops": {str(y): sorted(v) for y, v in tops.items()}}
    RESULTS.write_text(json.dumps(res, indent=1, ensure_ascii=False))
    REPORT.write_text(report(res, cfg, h))
    return res


def count():
    df = trades()
    ev = purchases(df)
    print(f"{df.doc_id.nunique()} rapporti, {len(df)} operazioni, {len(ev)} acquisti copiabili, {ev.member.nunique()} deputati, {ev.ticker.nunique()} ticker, {int(ev.call.sum())} su call")
    print(ev.groupby(ev.filed.str[:4]).size().to_string())


def main(argv):
    cmd = argv[0] if argv else ""
    if cmd == "prezzi":
        fetch_prices(purchases(trades()).ticker)
        return 0
    if cmd == "conta":
        count()
        return 0
    if cmd == "resoconto":
        saved = json.loads(RESULTS.read_text())
        REPORT.write_text(report(saved, load_config(), saved["config_sha256"]))
        return 0
    if cmd == "storico":
        res = run("--confirm" in argv)
        for k, r in res["results"].items():
            print(k, r["outcome"], r["events"], r["mean"], r["p"])
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
