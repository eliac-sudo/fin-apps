"""Pre-registration v21 (docs/PREREGISTRAZIONE_v21.md): after a weekend move of a Hyperliquid stock perpetual, does the stock
continue or reverse on Monday after the open?

    python -m bzd.v21 storico --confirm     once

Rules in config/setups_v21.json, whose SHA-256 is written in the pre-registration. Uses the v16 caches in data/v16.
"""
import hashlib, json, sys
from datetime import datetime, timezone

import numpy as np
import pandas as pd
from scipy import stats

from . import v16
from .recorder import BASE

CONFIG = BASE / "config" / "setups_v21.json"
DOC = BASE / "docs" / "PREREGISTRAZIONE_v21.md"
RESULTS = BASE / "config" / "validation_v21_storico.json"
REPORT = BASE / "docs" / "V21_STORICO.md"
LAST_REOPEN = pd.Timestamp("2026-12-07")
MIN_MOVE = 0.02


def load_config():
    return json.loads(CONFIG.read_text())


def config_hash():
    return hashlib.sha256(CONFIG.read_bytes()).hexdigest()


def check_frozen():
    if config_hash() not in DOC.read_text():
        raise SystemExit("lo SHA della configurazione non è nella pre-registrazione: niente test")


def raw_quotes(ticker):
    """Unadjusted daily open and close from the Yahoo answer cached by v16."""
    r = json.loads((v16.data_dir() / f"yahoo_{ticker}.json").read_text())["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    days = pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York").normalize().tz_localize(None)
    return pd.DataFrame({"open": q["open"], "close": q["close"]}, index=days).dropna().groupby(level=0).last()


def ny(day, hour):
    return pd.Timestamp(day.strftime("%Y-%m-%d") + f" {hour:02d}:00", tz="America/New_York").tz_convert("UTC")


def events(name, q, cand):
    """[(reopen day, w, m, gap)] for one market. cand: 1h candle open time -> close."""
    out = []
    days = list(q.index)
    for d0, d1 in zip(days, days[1:]):
        if (d1 - d0).days < 3 or d1 > LAST_REOPEN:
            continue
        a, b = cand.get(ny(d0, 16) - pd.Timedelta(hours=1)), cand.get(ny(d1, 8))
        if a is None or b is None or np.isnan(a) or np.isnan(b):
            continue
        w = b / a - 1
        m = q.close[d1] / q.open[d1] - 1
        gap = q.open[d1] / q.close[d0] - 1
        out.append((d1, w, m, gap))
    return out


def storico(confirm=False, log=print):
    cfg = load_config()
    check_frozen()
    if RESULTS.exists():
        raise SystemExit("v21 è già stato eseguito: si fa una volta sola")
    if not confirm:
        raise SystemExit("aggiungi --confirm: il test si fa una volta sola")
    c16 = v16.load_config()
    mk = [(n, t) for n, t, kind in v16.markets(c16, v16.universe()) if kind == "stock"]
    end_ms = int(pd.Timestamp("2026-12-08", tz="UTC").timestamp() * 1000)
    rows = []
    for n, t in mk:
        cfile = v16.data_dir() / f"candles_{n}.csv"
        if not cfile.exists():
            continue
        c = v16.candles(n, 0, end_ms)
        for d1, w, m, gap in events(n, raw_quotes(t), c):
            rows.append({"market": n, "reopen": d1, "w": w, "m": m, "gap": gap})
    d = pd.DataFrame(rows)
    ev = d[d.w.abs() >= MIN_MOVE].copy()
    ev["x"] = np.sign(ev.w) * ev.m
    wk = ev.groupby("reopen").x.mean()
    t, p = stats.ttest_1samp(wk, 0)
    big = ev[ev.w.abs() >= 0.05]
    share_in_open = float(np.median((d.gap / d.w)[d.w.abs() >= MIN_MOVE]))
    res = {"config_sha256": config_hash(), "run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "markets": int(d.market.nunique()), "market_weekends": int(len(d)), "events": int(len(ev)), "weekends": int(len(wk)),
           "mean_weekend": float(wk.mean()), "mean_event": float(ev.x.mean()), "t": float(t), "p": float(p),
           "outcome": "non informativa" if len(wk) < 15 else ("supportata" if p <= 0.05 else "non supportata"),
           "direction": "continua" if wk.mean() > 0 else "torna indietro",
           "share_weekends_continue": float((wk > 0).mean()), "median_share_of_move_in_open": share_in_open,
           "corr_gap_w": float(d.gap.corr(d.w)), "big_events": int(len(big)), "big_mean": float(big.x.mean()) if len(big) else None,
           "first": str(d.reopen.min().date()), "last": str(d.reopen.max().date())}
    RESULTS.write_text(json.dumps(res, indent=1, ensure_ascii=False))
    REPORT.write_text(report(res))
    return res


def pct(x, d=2):
    return "–" if x is None or x != x else f"{100 * x:+.{d}f}%".replace(".", ",").replace("-", "−")


def report(r):
    return "\n".join([
        "# v21: il fine settimana delle azioni su Hyperliquid, e il lunedì", "",
        f"Eseguito una volta sola il {r['run_at'][:10]} con `python -m bzd.v21 storico --confirm`, sulla configurazione `config/setups_v21.json` (SHA-256 `{r['config_sha256']}`) fissata prima in `docs/PREREGISTRAZIONE_v21.md`.", "",
        f"Dal {r['first']} al {r['last']}: {r['markets']} azioni ed ETF, {r['market_weekends']} fine settimana di un titolo, {r['events']} con il perpetuo mosso di almeno il 2% (in {r['weekends']} fine settimana).", "",
        f"**Dopo l'apertura del lunedì il titolo, nella direzione del fine settimana, fa in media {pct(r['mean_weekend'])} (per fine settimana; {pct(r['mean_event'])} per evento): {r['direction']}. t {r['t']:+.2f}, p {r['p']:.3f}: {r['outcome']}.**", "",
        f"Fine settimana in cui il lunedì continua: {100 * r['share_weekends_continue']:.0f}%. Con mosse di almeno il 5% ({r['big_events']} eventi): {pct(r['big_mean'])}.", "",
        f"Quanto del movimento del fine settimana è già nel prezzo di apertura: la mediana è il {100 * r['median_share_of_move_in_open']:.0f}%, correlazione tra salto d'apertura e mossa del perpetuo {r['corr_gap_w']:.2f}."]).replace("correlazione tra salto d'apertura e mossa del perpetuo 0.", "correlazione tra salto d'apertura e mossa del perpetuo 0,") + "\n"


def main(argv):
    cmd = argv[0] if argv else ""
    if cmd == "storico":
        print(json.dumps(storico("--confirm" in argv), indent=1, ensure_ascii=False))
        return 0
    if cmd == "resoconto":
        REPORT.write_text(report(json.loads(RESULTS.read_text())))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
