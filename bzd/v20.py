"""Pre-registration v20 (docs/PREREGISTRAZIONE_v20.md): the funding difference between Hyperliquid and Binance on the same coin.

    python -m bzd.v20 storico --confirm     once

Rules in config/setups_v20.json, whose SHA-256 is written in the pre-registration. Downloads cached in data/v20.
"""
import hashlib, json, os, sys, time, urllib.error, urllib.request
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from . import v19
from .recorder import BASE
from .v17 import one_sided, tbill

CONFIG = BASE / "config" / "setups_v20.json"
DOC = BASE / "docs" / "PREREGISTRAZIONE_v20.md"
RESULTS = BASE / "config" / "validation_v20_storico.json"
REPORT = BASE / "docs" / "V20_STORICO.md"
START, END = pd.Timestamp("2024-01-08", tz="UTC"), pd.Timestamp("2026-11-30", tz="UTC")
THRESH, LEG_COST, CAPITAL = 0.10, 0.001, 0.5


def load_config():
    return json.loads(CONFIG.read_text())


def config_hash():
    return hashlib.sha256(CONFIG.read_bytes()).hexdigest()


def check_frozen():
    if config_hash() not in DOC.read_text():
        raise SystemExit("lo SHA della configurazione non è nella pre-registrazione: niente test")


def data_dir():
    p = Path(os.environ.get("BZD_DATA", BASE / "data")) / "v20"
    p.mkdir(parents=True, exist_ok=True)
    return p


def get(url, cache):
    p = data_dir() / cache
    if p.exists():
        return json.loads(p.read_text())
    for k in range(6):
        try:
            raw = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()
            break
        except urllib.error.HTTPError as e:
            if e.code == 400:
                raw = b"[]"
                break
            if e.code not in (418, 429, 500, 502, 503) or k == 5:
                raise
            time.sleep(15 * (k + 1))
        except (urllib.error.URLError, TimeoutError):
            if k == 5:
                raise
            time.sleep(15 * (k + 1))
    p.write_bytes(raw)
    time.sleep(0.3)
    return json.loads(raw)


def hl_funding(coin, start, end):
    """Hourly Hyperliquid funding as a Series indexed by settlement time."""
    rows, s, e = [], int(start.timestamp() * 1000), int(end.timestamp() * 1000)
    while s < e:
        x = v19.info({"type": "fundingHistory", "coin": coin, "startTime": s, "endTime": e}, f"../v20/hl_{coin}_{s}.json")
        if not x:
            break
        rows += [(k["time"], float(k["fundingRate"])) for k in x]
        if len(x) < 500:
            break
        s = x[-1]["time"] + 1
    return pd.Series([f for _, f in rows], index=pd.to_datetime([t for t, _ in rows], unit="ms", utc=True), dtype=float).sort_index()


def bn_funding(sym, start, end):
    rows, s, e = [], int(start.timestamp() * 1000), int(end.timestamp() * 1000)
    while s < e:
        x = get(f"https://fapi.binance.com/fapi/v1/fundingRate?symbol={sym}&startTime={s}&endTime={e}&limit=1000", f"bnf_{sym}_{s}.json")
        if not x:
            break
        rows += [(k["fundingTime"], float(k["fundingRate"])) for k in x]
        if len(x) < 1000:
            break
        s = x[-1]["fundingTime"] + 1
    return pd.Series([f for _, f in rows], index=pd.to_datetime([t for t, _ in rows], unit="ms", utc=True), dtype=float).sort_index()


def bn_opens(sym, start, end):
    rows, s, e = [], int(start.timestamp() * 1000), int(end.timestamp() * 1000)
    while s < e:
        x = get(f"https://fapi.binance.com/fapi/v1/klines?symbol={sym}&interval=1d&startTime={s}&endTime={e}&limit=1500", f"bnk_{sym}_{s}.json")
        if not x:
            break
        rows += [(k[0], float(k[1])) for k in x]
        if len(x) < 1500:
            break
        s = x[-1][0] + 1
    return pd.Series([o for _, o in rows], index=pd.to_datetime([t for t, _ in rows], unit="ms", utc=True), dtype=float)


def window_sum(f, a, b):
    """Funding settled in (a, b]."""
    return float(f[(f.index > a) & (f.index <= b)].sum())


def simulate(fh, fb, ph, pb, days):
    """Daily returns on notional for one coin, plus the position held each day (+1 short HL / long Binance, -1 the opposite, 0 flat)."""
    out, held, pos = [], [], 0
    for D in days:
        s = (window_sum(fh, D - pd.Timedelta(days=7), D) - window_sum(fb, D - pd.Timedelta(days=7), D)) * 365 / 7
        want = 1 if s > THRESH else -1 if s < -THRESH else 0
        cost = LEG_COST * 2 * abs(want - pos)  # 0.2% to open or close both legs, 0.4% to flip
        pos = want
        nxt = D + pd.Timedelta(days=1)
        r = 0.0
        if pos and D in ph.index and nxt in ph.index and D in pb.index and nxt in pb.index:
            fund = window_sum(fh, D, nxt) - window_sum(fb, D, nxt)
            price = (pb[nxt] / pb[D] - 1) - (ph[nxt] / ph[D] - 1)
            r = pos * (fund + price)
        elif pos:
            pos, cost = 0, cost + LEG_COST * 2  # a venue has no price: close
        out.append(r - cost)
        held.append(pos)
    return pd.DataFrame({"r": out, "pos": held}, index=days)


def universe(log=print):
    meta = v19.info({"type": "meta"}, "meta.json")["universe"]
    coins = []
    for a in meta:
        n = a["name"]
        if n.startswith("k") and n[1:2].isupper():
            continue
        o = v19.daily(n)
        if o.empty or o.index[0] >= pd.Timestamp("2024-01-01", tz="UTC"):
            continue
        first = get(f"https://fapi.binance.com/fapi/v1/fundingRate?symbol={n}USDT&startTime={int(pd.Timestamp('2023-12-20', tz='UTC').timestamp() * 1000)}&limit=5", f"bnprobe_{n}.json")
        if first and first[0]["fundingTime"] <= int(pd.Timestamp("2024-01-01", tz="UTC").timestamp() * 1000):
            coins.append(n)
    return coins


def storico(confirm=False, log=print):
    cfg = load_config()
    check_frozen()
    if RESULTS.exists():
        raise SystemExit("v20 è già stato eseguito: si fa una volta sola")
    if not confirm:
        raise SystemExit("aggiungi --confirm: il test si fa una volta sola")
    coins = universe(log)
    log(f"{len(coins)} monete", flush=True)
    days = pd.date_range(START, END, freq="D")
    a, b = START - pd.Timedelta(days=8), END + pd.Timedelta(days=1)
    per, desc = {}, {}
    for k, c in enumerate(coins):
        fh, fb = hl_funding(c, a, b), bn_funding(f"{c}USDT", a, b)
        ph, pb = v19.daily(c), bn_opens(f"{c}USDT", a, b)
        d = simulate(fh, fb, ph, pb, days)
        per[c] = d
        desc[c] = {"open_share": float((d.pos != 0).mean()), "year": float(d.r.sum() / CAPITAL / (len(days) / 365))}
        log(f"{k + 1}/{len(coins)} {c}", flush=True)
    port = pd.concat({c: d.r for c, d in per.items()}, axis=1).mean(axis=1) / CAPITAL
    rf = (tbill().resample("ME").mean() / 12)
    m = port.groupby(port.index.tz_localize(None).to_period("M")).sum()
    rf_m = rf.groupby(rf.index.to_period("M")).last().reindex(m.index).ffill()
    ex = m - rf_m
    t, p = one_sided(ex)
    res = {"config_sha256": config_hash(), "run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "coins": len(coins), "months": int(len(ex)), "mean_month": float(ex.mean()), "year": float(ex.mean() * 12),
           "total_year": float(m.mean() * 12), "tbill_year": float(rf_m.mean() * 12), "worst_month": float(ex.min()),
           "share_up": float((ex > 0).mean()), "t": t, "p": p, "outcome": "supportata" if p <= 0.05 else "non supportata",
           "open_share": float(np.mean([v["open_share"] for v in desc.values()])),
           "by_year": {str(y): float(v) for y, v in m.groupby(m.index.year).sum().items()},
           "per_coin": dict(sorted(desc.items(), key=lambda kv: -kv[1]["year"]))}
    RESULTS.write_text(json.dumps(res, indent=1, ensure_ascii=False))
    REPORT.write_text(report(res))
    return res


def pct(x, d=2):
    return "–" if x is None or x != x else f"{100 * x:+.{d}f}%".replace(".", ",").replace("-", "−")


def report(r):
    L = ["# v20: la differenza di funding tra Hyperliquid e Binance", "",
         f"Eseguito una volta sola il {r['run_at'][:10]} con `python -m bzd.v20 storico --confirm`, sulla configurazione `config/setups_v20.json` (SHA-256 `{r['config_sha256']}`) fissata prima in `docs/PREREGISTRAZIONE_v20.md`.", "",
         "Regola: ogni giorno, per ogni moneta, se negli ultimi 7 giorni il funding di Hyperliquid ha pagato più di quello di Binance di oltre il 10% l'anno, short su Hyperliquid e long su Binance (al contrario se è più basso); altrimenti fermi. Capitale metà dell'importo, costi 0,1% per gamba a ogni apertura o chiusura.", "",
         f"**{r['coins']} monete, {r['months']} mesi: {pct(r['total_year'])} l'anno sul capitale contro {pct(r['tbill_year'])} dei T-bill, {pct(r['year'])} sopra; t {r['t']:+.2f}, p {r['p']:.3f}: {r['outcome']}.**", "",
         f"Mese peggiore sopra i T-bill {pct(r['worst_month'])}; mesi sopra i T-bill {100 * r['share_up']:.0f}%; giorni con una posizione aperta {100 * r['open_share']:.0f}%.", "",
         "| Anno | Rendimento sul capitale |", "|---|---:|"]
    L += [f"| {y} | {pct(v)} |" for y, v in r["by_year"].items()]
    L += ["", "| Moneta | All'anno (sul capitale di quella moneta) | Giorni aperti |", "|---|---:|---:|"]
    L += [f"| {c} | {pct(v['year'] * 1)} | {100 * v['open_share']:.0f}% |" for c, v in r["per_coin"].items()]
    return "\n".join(L) + "\n"


def main(argv):
    cmd = argv[0] if argv else ""
    if cmd == "storico":
        r = storico("--confirm" in argv)
        print(json.dumps({k: v for k, v in r.items() if k != "per_coin"}, indent=1, ensure_ascii=False))
        return 0
    if cmd == "resoconto":
        REPORT.write_text(report(json.loads(RESULTS.read_text())))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
