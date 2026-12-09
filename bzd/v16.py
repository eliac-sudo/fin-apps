"""Pre-registration v16 (docs/PREREGISTRAZIONE_v16.md): the funding carry on Hyperliquid's stock and index perpetuals (xyz),
hedged with the real stock or ETF.

    python -m bzd.v16 scarica               funding, 1h candles and Yahoo prices into data/v16 (resumable, no returns)
    python -m bzd.v16 storico --confirm     H1 and H2, once
    python -m bzd.v16 stato                 forward test so far: trading days and markets counted, no returns
    python -m bzd.v16 giudizio --confirm    forward test (config/setups_v16_futuro.json), once, on or after 2027-06-10

Rules in config/setups_v16.json, whose SHA-256 is written in the pre-registration.
"""
import hashlib, json, os, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from .recorder import BASE
from .v15 import tbill_daily

CONFIG = BASE / "config" / "setups_v16.json"
DOC = BASE / "docs" / "PREREGISTRAZIONE_v16.md"
RESULTS = BASE / "config" / "validation_v16_storico.json"
REPORT = BASE / "docs" / "V16_STORICO.md"
INFO = "https://api.hyperliquid.xyz/info"
LEV = 1.25
COST_YEAR = 0.003
US_EXCHANGES = {"NMS", "NGM", "NCM", "NYQ", "PCX", "ASE", "BTS", "NAS", "NYS", "PNK"}
HOUR = 3_600_000
GUARD = 0.02  # config markets.mapping_guard


def load_config():
    return json.loads(CONFIG.read_text())


def config_hash():
    return hashlib.sha256(CONFIG.read_bytes()).hexdigest()


def check_frozen():
    if config_hash() not in DOC.read_text():
        raise SystemExit("lo SHA della configurazione non è nella pre-registrazione: niente test")


def data_dir():
    p = Path(os.environ.get("BZD_DATA", BASE / "data")) / "v16"
    p.mkdir(parents=True, exist_ok=True)
    return p


def info(body, tries=6):
    req = urllib.request.Request(INFO, json.dumps(body).encode(), {"Content-Type": "application/json"})
    for k in range(tries):
        try:
            return json.loads(urllib.request.urlopen(req, timeout=60).read())
        except urllib.error.HTTPError as e:
            if e.code != 429 or k == tries - 1:
                raise
            time.sleep(10 * (k + 1))


def universe():
    """Every xyz market name, delisted ones included, without the 'xyz:' prefix."""
    return [a["name"].split(":", 1)[1] for a in info({"type": "meta", "dex": "xyz"})["universe"]]


# ---- data, cached in data/v16

def funding(name, gap=1.0):
    """Hourly funding of xyz:<name>, all history; cached and extended from the last saved hour."""
    p = data_dir() / f"funding_{name}.csv"
    old = pd.read_csv(p) if p.exists() else pd.DataFrame(columns=["t", "funding"])
    s = int(old.t.max()) + 1 if len(old) else 0
    rows = []
    while True:
        x = info({"type": "fundingHistory", "coin": f"xyz:{name}", "startTime": s})
        if not x:
            break
        rows += [(k["time"], float(k["fundingRate"])) for k in x]
        if len(x) < 100:
            break
        s = x[-1]["time"] + 1
        time.sleep(gap)
    d = pd.concat([old, pd.DataFrame(rows, columns=["t", "funding"])]).drop_duplicates("t").sort_values("t")
    d.to_csv(p, index=False)
    return pd.Series(d.funding.astype(float).values, index=pd.to_datetime(d.t.astype("int64"), unit="ms", utc=True))


def candles(name, start_ms, end_ms, gap=1.0):
    """Hourly candles of xyz:<name>: open time -> close price."""
    p = data_dir() / f"candles_{name}.csv"
    old = pd.read_csv(p) if p.exists() else pd.DataFrame(columns=["t", "c"])
    s = int(old.t.max()) + HOUR if len(old) else start_ms
    rows = []
    while s < end_ms:
        x = info({"type": "candleSnapshot", "req": {"coin": f"xyz:{name}", "interval": "1h", "startTime": s, "endTime": end_ms}})
        if not x:
            break
        rows += [(k["t"], float(k["c"])) for k in x]
        if x[-1]["t"] + HOUR <= s:
            break
        s = x[-1]["t"] + HOUR
        time.sleep(gap)
    d = pd.concat([old, pd.DataFrame(rows, columns=["t", "c"])]).drop_duplicates("t").sort_values("t")
    d.to_csv(p, index=False)
    return pd.Series(d.c.astype(float).values, index=pd.to_datetime(d.t.astype("int64"), unit="ms", utc=True))


def yahoo(ticker, tag=""):
    """(meta, adjusted closes by date) from Yahoo since 2025-06-01; raw answer cached. None if Yahoo has nothing."""
    p = data_dir() / f"yahoo_{tag}{ticker}.json"
    if not p.exists():
        u = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(ticker)}?interval=1d&period1=1748736000&period2={int(time.time())}"
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=30) as r:
                p.write_bytes(r.read())
        except urllib.error.HTTPError as e:
            if e.code != 404:
                raise
            p.write_text("{}")
        time.sleep(0.4)
    try:
        res = json.loads(p.read_text())["chart"]["result"][0]
        adj = res["indicators"]["adjclose"][0]["adjclose"]
    except (KeyError, TypeError, IndexError):
        return None
    days = pd.to_datetime(res["timestamp"], unit="s", utc=True).tz_convert("America/New_York").normalize().tz_localize(None)
    return res["meta"], pd.Series(adj, index=days, dtype=float).dropna().groupby(level=0).last()


def markets(cfg, names):
    """[(xyz name, underlying ticker, kind)] by the pre-registered rule."""
    out = [(n, t, "index") for n, t in cfg["markets"]["index"].items() if n in names]
    skip = set(cfg["markets"]["excluded"]) | set(cfg["markets"]["index"])
    for n in names:
        if n in skip:
            continue
        y = yahoo(n)
        if y and y[0].get("instrumentType") in ("EQUITY", "ETF") and y[0].get("exchangeName") in US_EXCHANGES:
            out.append((n, n, "stock"))
    return out


# ---- the measure

def us_close(day):
    return pd.Timestamp(day.strftime("%Y-%m-%d") + " 16:00", tz="America/New_York").tz_convert("UTC")


def daily(fund, cand, under, tb, start, end):
    """Daily rows for one market: funding, basis and total return on capital, T-bill and excess, by trading day D1."""
    days = [d for d in under.index if start <= d <= end]
    perp = {d: cand.get(us_close(d) - pd.Timedelta(hours=1)) for d in days}
    cum_t, cum_f = fund.index, np.r_[0.0, fund.cumsum().values]
    at = lambda ts: cum_f[cum_t.searchsorted(ts, side="right")]
    rows = []
    for d0, d1 in zip(days, days[1:]):
        p0, p1 = perp[d0], perp[d1]
        if p0 is None or p1 is None or np.isnan(p0) or np.isnan(p1):
            continue
        n = (d1 - d0).days
        f = at(us_close(d1)) - at(us_close(d0))
        ru, rp = under[d1] / under[d0] - 1, p1 / p0 - 1
        tbr = tb.get(pd.Timestamp(d1, tz="UTC"), np.nan) * n / 365
        total = (f + ru - rp) / LEV - COST_YEAR * n / 365 / LEV
        rows.append({"day": d1, "funding": f / LEV, "basis": (ru - rp) / LEV, "total": total, "tbill": tbr, "excess": total - tbr, "gap": abs(ru - rp)})
    return pd.DataFrame(rows).set_index("day") if rows else pd.DataFrame()


def weekly(df):
    iso = df.index.isocalendar()
    return df.groupby([iso.year.values, iso.week.values]).sum()


def one_sided(x):
    x = np.asarray(x, float)
    t = stats.ttest_1samp(x, 0).statistic
    return float(t), float(stats.t.sf(t, len(x) - 1))


def holm(ps, alpha):
    order = sorted(ps, key=ps.get)
    out, stop = {}, False
    for i, k in enumerate(order):
        stop = stop or ps[k] > alpha / (len(order) - i)
        out[k] = not stop
    return out


def collect(cfg, log=print):
    names = universe()
    mk = markets(cfg, names)
    end = pd.Timestamp(cfg["end"][:10])
    end_ms = int((pd.Timestamp(cfg["end"][:10], tz="UTC") + pd.Timedelta(days=2)).timestamp() * 1000)
    data = {}
    for k, (n, t, kind) in enumerate(mk):
        f = funding(n)
        f = f[f.index <= pd.Timestamp(cfg["end"][:10], tz="UTC") + pd.Timedelta(days=2)]
        if f.empty:
            continue
        start_ms = int(f.index[0].timestamp() * 1000) // HOUR * HOUR
        c = candles(n, start_ms, end_ms)
        data[n] = (t, kind, f, c, yahoo(t)[1])
        log(f"{k + 1}/{len(mk)} {n}", flush=True)
    return data


def storico(confirm=False, log=print):
    cfg = load_config()
    check_frozen()
    if RESULTS.exists():
        raise SystemExit("v16 è già stato eseguito: si fa una volta sola")
    if not confirm:
        raise SystemExit("aggiungi --confirm: il test si fa una volta sola")
    data = collect(cfg, log)
    end = pd.Timestamp(cfg["end"][:10])
    all_days = pd.date_range("2025-06-01", cfg["end"][:10], freq="D", tz="UTC")
    tb = tbill_daily(all_days)
    per, dropped, desc = {}, [], {}
    for n, (t, kind, f, c, u) in data.items():
        start = (f.index[0] + pd.Timedelta(days=7)).tz_localize(None).normalize()
        d = daily(f, c, u, tb, start, end)
        if len(d) < 5:
            continue
        gap = float(d.gap.median())
        if gap > GUARD:
            dropped.append({"market": n, "ticker": t, "median_gap": gap})
            continue
        per[n] = d
        yrs = len(d) and (d.index[-1] - d.index[0]).days / 365 or 1
        desc[n] = {"ticker": t, "kind": kind, "from": str(d.index[0].date()), "days": int(len(d)), "median_gap": gap,
                   "funding_year": float(d.funding.sum() / yrs), "basis_year": float(d.basis.sum() / yrs),
                   "total_year": float(d.total.sum() / yrs), "tbill_year": float(d.tbill.sum() / yrs), "excess_year": float(d.excess.sum() / yrs)}
    res = {"config_sha256": config_hash(), "run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "markets": desc, "dropped": dropped}

    def block(w, name):
        x = w.excess
        b = {"name": name, "weeks": int(len(x)), "mean_week": float(x.mean()), "year": float(x.mean() * 52),
             "total_year": float(w.total.mean() * 52), "tbill_year": float(w.tbill.mean() * 52), "funding_year": float(w.funding.mean() * 52),
             "basis_year": float(w.basis.mean() * 52), "worst_week": float(x.min()), "share_above": float((x > 0).mean())}
        b["t"], b["p"] = one_sided(x) if len(x) >= 2 else (float("nan"), 1.0)
        b["informative"] = len(x) >= 20
        return b

    wk = {n: weekly(d) for n, d in per.items()}
    H = {}
    if "SP500" in wk:
        H["H1"] = block(wk["SP500"], cfg["H1"]["name"])
    stocks = [n for n in wk if desc[n]["kind"] == "stock"]
    if stocks:
        cols = ["excess", "total", "tbill", "funding", "basis"]
        basket = pd.concat({n: wk[n][cols] for n in stocks}).groupby(level=[1, 2]).mean()
        H["H2"] = block(basket, cfg["H2"]["name"])
        H["H2"]["markets"] = len(stocks)
        H["H2"]["markets_per_week_median"] = float(pd.concat({n: wk[n].excess for n in stocks}).groupby(level=[1, 2]).size().median())
    if "XYZ100" in wk:
        res["XYZ100"] = block(wk["XYZ100"], "Nasdaq: short xyz:XYZ100, long QQQ")
    keep = holm({k: v["p"] for k, v in H.items() if v["informative"]}, cfg.get("alpha", 0.05))
    for k, v in H.items():
        v["outcome"] = "non informativa" if not v["informative"] else ("supportata" if keep[k] else "non supportata")
    res.update(H)
    RESULTS.write_text(json.dumps(res, indent=1, ensure_ascii=False, default=str))
    REPORT.write_text(report(res))
    return res


def scarica(log=print):
    """Downloads everything the test needs; computes no returns."""
    cfg = load_config()
    collect(cfg, log)


# ---- report

def pct(x, d=2):
    return "–" if x is None or x != x else f"{100 * x:+.{d}f}%".replace(".", ",").replace("-", "−")


def num(x):
    return "–" if x != x else f"{x:+.2f}".replace(".", ",").replace("-", "−")


def report(res):
    L = ["# v16: incassare il funding sui perpetui di azioni di Hyperliquid", "",
         f"Eseguito una volta sola il {res['run_at'][:10]} con `python -m bzd.v16 storico --confirm`, sulla configurazione `config/setups_v16.json` (SHA-256 `{res['config_sha256']}`) fissata prima in `docs/PREREGISTRAZIONE_v16.md`.", "",
         "Posizione: short sul perpetuo `xyz` di Hyperliquid e long sullo stesso importo del titolo vero (dividendi compresi), riallineati a ogni chiusura di Wall Street. Capitale = importo × 1,25. Costi 0,3% l'anno. Il confronto è con i T-bill.", "",
         "| | Settimane | Sopra i T-bill all'anno | t | p | Esito | Rende all'anno | di cui funding | di cui scarto prezzi | T-bill | Settimana peggiore |",
         "|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|"]
    for k in ("H1", "H2", "XYZ100"):
        if k in res:
            b = res[k]
            L.append(f"| {k if k != 'XYZ100' else 'Nasdaq (descrittivo)'}: {b['name']} | {b['weeks']} | {pct(b['year'])} | {num(b['t'])} | {b['p']:.3f} | {b.get('outcome', '–')} | {pct(b['total_year'])} | {pct(b['funding_year'])} | {pct(b['basis_year'])} | {pct(b['tbill_year'])} | {pct(b['worst_week'])} |".replace("| 0.", "| 0,"))
    if "H2" in res:
        L += ["", f"Il paniere ha {res['H2']['markets']} mercati, in media {res['H2']['markets_per_week_median']:.0f} attivi per settimana. Una settimana sopra i T-bill nel {100 * res['H2']['share_above']:.0f}% dei casi."]
    L += ["", "## Per mercato (descrittivo, all'anno sul capitale)", "", "| Mercato | Titolo | Dal | Funding | Scarto prezzi | Totale | T-bill | Scarto tipico al giorno |", "|---|---|---|---:|---:|---:|---:|---:|"]
    for n, d in sorted(res["markets"].items(), key=lambda kv: -kv[1]["total_year"]):
        L.append(f"| {n} | {d['ticker']} | {d['from']} | {pct(d['funding_year'], 1)} | {pct(d['basis_year'], 1)} | {pct(d['total_year'], 1)} | {pct(d['tbill_year'], 1)} | {pct(d['median_gap'], 2)} |")
    if res["dropped"]:
        L += ["", "Tolti perché il titolo non segue il perpetuo (scarto tipico sopra il 2% al giorno): " + ", ".join(f"{d['market']} ({pct(d['median_gap'])})" for d in res["dropped"]) + "."]
    return "\n".join(L) + "\n"


# ---- forward test (config/setups_v16_futuro.json, amendment in docs/PREREGISTRAZIONE_v16.md)

FWD_CONFIG = BASE / "config" / "setups_v16_futuro.json"
FWD_RESULTS = BASE / "config" / "validation_v16_futuro.json"
FWD_START = pd.Timestamp("2026-12-10")
DATA_ERROR = 0.20


def check_frozen_fwd():
    check_frozen()
    if hashlib.sha256(FWD_CONFIG.read_bytes()).hexdigest() not in DOC.read_text():
        raise SystemExit("lo SHA della prova futura non è nella pre-registrazione: niente giudizio")


def ctx_price(name, ts, max_minutes=10):
    """Mark price of xyz:<name> from the recorder's snapshots nearest to ts, if one is within max_minutes."""
    import gzip
    folder = Path(os.environ.get("BZD_DATA", BASE / "data")) / "raw" / "hl_ctx_xyz" / ts.strftime("%Y-%m-%d")
    best = None
    for f in folder.glob("*.json.gz") if folder.exists() else []:
        t = pd.Timestamp(ts.strftime("%Y-%m-%d") + " " + f.name[:2] + ":" + f.name[2:4] + ":" + f.name[4:6], tz="UTC")
        gap = abs((t - ts).total_seconds()) / 60
        if gap <= max_minutes and (best is None or gap < best[0]):
            best = (gap, f)
    if not best:
        return None
    meta, ctxs = json.loads(gzip.open(best[1]).read())[:2]
    for a, c in zip(meta["universe"], ctxs):
        if a["name"] == f"xyz:{name}":
            return float(c["markPx"])
    return None


def with_fallback(name, cand, days):
    """Candles plus, for each needed close missing among them, the recorder's mark price."""
    extra = {}
    for d in days:
        key = us_close(d) - pd.Timedelta(hours=1)
        if key not in cand.index:
            px = ctx_price(name, us_close(d))
            if px:
                extra[key] = px
    return pd.concat([cand, pd.Series(extra, dtype=float)]).sort_index() if extra else cand


def full_weeks(df, start, end):
    """ISO weeks wholly inside [start, end]."""
    iso = df.index.isocalendar()
    monday = df.index - pd.to_timedelta(df.index.weekday, unit="D")
    keep = (monday >= start) & (monday + pd.Timedelta(days=6) <= end)
    return df[keep]


def forward(cfg, fcfg, end, log=print):
    names = universe()
    mk = markets(cfg, names)
    tag = end.strftime("%Y%m%d") + "_"
    end_ms = int((pd.Timestamp(end, tz="UTC") + pd.Timedelta(days=1)).timestamp() * 1000)
    tb = tbill_daily(pd.date_range("2026-11-01", end, freq="D", tz="UTC"))
    per = {}
    for n, t, kind in mk:
        f = funding(n)
        if f.empty:
            continue
        y = yahoo(t, tag)
        if not y:
            continue
        u = y[1]
        start = max(FWD_START, (f.index[0] + pd.Timedelta(days=7)).tz_localize(None).normalize())
        days = [d for d in u.index if start <= d <= end]
        if len(days) < 2:
            continue
        c = candles(n, int(pd.Timestamp(start - pd.Timedelta(days=3), tz="UTC").timestamp() * 1000) // HOUR * HOUR, end_ms)
        d = daily(f, with_fallback(n, c, days), u, tb, start, end)
        if d.empty or d.gap.median() > GUARD:
            continue
        per[n] = (kind, full_weeks(d[d.gap <= DATA_ERROR], FWD_START, end))
    return per


def stato():
    check_frozen_fwd()
    fcfg = json.loads(FWD_CONFIG.read_text())
    today = pd.Timestamp.now().normalize()
    if today <= FWD_START:
        print("la prova parte il 10 dicembre 2026: ancora nessun giorno")
        return
    n = len(pd.bdate_range(FWD_START + pd.Timedelta(days=1), min(today, pd.Timestamp(fcfg["judge_on"]))))
    print(f"giorni di borsa contati circa {n}; giudizio il {fcfg['judge_on']}. I rendimenti non si guardano prima.")


def giudizio(confirm=False):
    cfg = load_config()
    fcfg = json.loads(FWD_CONFIG.read_text())
    check_frozen_fwd()
    if FWD_RESULTS.exists():
        raise SystemExit("la prova futura di v16 è già stata giudicata: si fa una volta sola")
    judge = pd.Timestamp(fcfg["judge_on"])
    if pd.Timestamp.now() < judge:
        raise SystemExit(f"il giudizio è il {fcfg['judge_on']}: prima non si guardano i rendimenti")
    if not confirm:
        raise SystemExit("aggiungi --confirm: il giudizio si fa una volta sola")
    per = forward(cfg, fcfg, judge)
    cols = ["excess", "total", "tbill", "funding", "basis"]
    stocks = {n: weekly(d)[cols] for n, (k, d) in per.items() if k == "stock" and len(d)}
    basket = pd.concat(stocks).groupby(level=[1, 2]).mean()
    x = basket.excess
    t, p = one_sided(x)
    res = {"config_sha256": hashlib.sha256(FWD_CONFIG.read_bytes()).hexdigest(), "run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "H": {"name": fcfg["H"]["name"], "weeks": int(len(x)), "markets": len(stocks), "mean_week": float(x.mean()), "year": float(x.mean() * 52),
                 "total_year": float(basket.total.mean() * 52), "tbill_year": float(basket.tbill.mean() * 52), "funding_year": float(basket.funding.mean() * 52),
                 "basis_year": float(basket.basis.mean() * 52), "worst_week": float(x.min()), "share_above": float((x > 0).mean()), "t": t, "p": p,
                 "outcome": "supportata" if p <= 0.05 else "non supportata"}}
    if "SP500" in per and len(per["SP500"][1]):
        w = weekly(per["SP500"][1])
        res["SP500"] = {"weeks": int(len(w)), "year": float(w.excess.mean() * 52), "total_year": float(w.total.mean() * 52)}
    FWD_RESULTS.write_text(json.dumps(res, indent=1, ensure_ascii=False))
    return res


def main(argv):
    cmd = argv[0] if argv else ""
    if cmd == "scarica":
        scarica()
        return 0
    if cmd == "storico":
        r = storico("--confirm" in argv)
        print(json.dumps({k: r[k] for k in ("H1", "H2", "XYZ100") if k in r}, indent=1, ensure_ascii=False))
        return 0
    if cmd == "stato":
        stato()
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
