"""Pre-registration v18 (docs/PREREGISTRAZIONE_v18.md): two cited academic anomalies after their samples.

    python -m bzd.v18 storico --confirm     H1 time-series momentum across asset classes, H2 turn of the month; once

Rules in config/setups_v18.json, whose SHA-256 is written in the pre-registration. Yahoo downloads cached in data/v18.
"""
import hashlib, json, os, sys, time, urllib.parse, urllib.request
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from .recorder import BASE
from .v17 import holm, one_sided, tbill

CONFIG = BASE / "config" / "setups_v18.json"
DOC = BASE / "docs" / "PREREGISTRAZIONE_v18.md"
RESULTS = BASE / "config" / "validation_v18_storico.json"
REPORT = BASE / "docs" / "V18_STORICO.md"
TARGET, CAP, COST = 0.10, 3.0, 0.0002


def load_config():
    return json.loads(CONFIG.read_text())


def config_hash():
    return hashlib.sha256(CONFIG.read_bytes()).hexdigest()


def check_frozen():
    if config_hash() not in DOC.read_text():
        raise SystemExit("lo SHA della configurazione non è nella pre-registrazione: niente test")


def data_dir():
    p = Path(os.environ.get("BZD_DATA", BASE / "data")) / "v18"
    p.mkdir(parents=True, exist_ok=True)
    return p


def yahoo(sym):
    p = data_dir() / f"yahoo_{sym}.json"
    if not p.exists():
        u = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?interval=1d&period1=631152000&period2={int(time.time())}"
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60) as r:
            p.write_bytes(r.read())
        time.sleep(0.4)
    r = json.loads(p.read_text())["chart"]["result"][0]
    return pd.Series(r["indicators"]["adjclose"][0]["adjclose"], index=pd.to_datetime(r["timestamp"], unit="s").normalize(), dtype=float).dropna()


# ---- H1 time-series momentum

def tsmom(prices, rf_daily):
    """Monthly portfolio returns, indexed by the month earned. prices: DataFrame of daily closes; rf_daily: annual T-bill rate by day."""
    me = prices.resample("ME").last()
    rf_m = (rf_daily.resample("ME").mean() / 12).reindex(me.index).ffill()
    ret_m = me.pct_change()
    daily_ret = prices.pct_change()
    vol = daily_ret.rolling(63, min_periods=50).std().resample("ME").last() * np.sqrt(252)
    out = {}
    for i in range(12, len(me.index) - 1):
        m0, m1 = me.index[i], me.index[i + 1]
        past = me.iloc[i] / me.iloc[i - 12] - 1 - rf_m.iloc[i - 11:i + 1].sum()
        pos = np.sign(past) * (TARGET / vol.loc[m0]).clip(upper=CAP)
        r = pos * (ret_m.loc[m1] - rf_m.loc[m1])
        r = r[past.notna() & vol.loc[m0].notna() & ret_m.loc[m1].notna()]
        if len(r):
            out[m1] = r.mean() - COST
    return pd.Series(out)


def h1(cfg):
    prices = pd.DataFrame({a: yahoo(a) for a in cfg["H1"]["assets"]})
    rf = tbill()
    s = tsmom(prices, rf)
    main = s["2010-01":"2026-11"]
    old = s[:"2009-12"]
    t, p = one_sided(main)
    spy = prices["SPY"].resample("ME").last().pct_change().reindex(main.index)
    return {"name": cfg["H1"]["name"], "months": int(len(main)), "mean": float(main.mean()), "year": float(main.mean() * 12),
            "vol_year": float(main.std() * np.sqrt(12)), "worst": float(main.min()), "share_up": float((main > 0).mean()),
            "corr_spy": float(main.corr(spy)), "t": t, "p": p,
            "before_2010": {"months": int(len(old)), "from": str(old.index[0].date()) if len(old) else None, "year": float(old.mean() * 12) if len(old) else None},
            "by_year": {str(y): float(v) for y, v in main.groupby(main.index.year).sum().items()}}


# ---- H2 turn of the month

def tom_flags(days):
    """True on the last trading day of each month and the first three of the next."""
    s = pd.Series(days, index=days)
    month = s.dt.to_period("M")
    rank = s.groupby(month).cumcount()
    rank_end = s.groupby(month).cumcount(ascending=False)
    return ((rank <= 2) | (rank_end == 0)).values


def h2(cfg):
    spy = yahoo("SPY")
    r = spy.pct_change().dropna()
    flag = pd.Series(tom_flags(r.index), index=r.index)
    r, flag = r["2006-01":"2026-11"], flag["2006-01":"2026-11"]
    a, b = r[flag], r[~flag]
    t, p2 = stats.ttest_ind(a, b, equal_var=False)
    p = float(p2 / 2 if t > 0 else 1 - p2 / 2)
    rf = (tbill().reindex(r.index).ffill() / 252)
    only = np.where(flag, r, rf)
    yrs = len(r) / 252
    return {"name": cfg["H2"]["name"], "days_window": int(len(a)), "days_other": int(len(b)), "mean_window": float(a.mean()), "mean_other": float(b.mean()),
            "diff": float(a.mean() - b.mean()), "t": float(t), "p": p,
            "window_only_year": float(np.prod(1 + only) ** (1 / yrs) - 1), "always_year": float(np.prod(1 + r) ** (1 / yrs) - 1),
            "window_share_of_gain": float(np.log1p(a).sum() / np.log1p(r).sum()),
            "by_year": {str(y): {"window": float(g[flag[g.index]].mean()), "other": float(g[~flag[g.index]].mean())} for y, g in r.groupby(r.index.year)}}


def storico(confirm=False):
    cfg = load_config()
    check_frozen()
    if RESULTS.exists():
        raise SystemExit("v18 è già stato eseguito: si fa una volta sola")
    if not confirm:
        raise SystemExit("aggiungi --confirm: il test si fa una volta sola")
    res = {"config_sha256": config_hash(), "run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "H1": h1(cfg), "H2": h2(cfg)}
    keep = holm({k: res[k]["p"] for k in ("H1", "H2")})
    for k in ("H1", "H2"):
        res[k]["outcome"] = "supportata" if keep[k] else "non supportata"
    RESULTS.write_text(json.dumps(res, indent=1, ensure_ascii=False))
    REPORT.write_text(report(res))
    return res


def pct(x, d=2):
    return "–" if x is None or x != x else f"{100 * x:+.{d}f}%".replace(".", ",").replace("-", "−")


def num(x):
    return f"{x:+.2f}".replace(".", ",").replace("-", "−")


def report(res):
    A, B = res["H1"], res["H2"]
    L = ["# v18: due anomalie accademiche, dopo gli studi", "",
         f"Eseguito una volta sola il {res['run_at'][:10]} con `python -m bzd.v18 storico --confirm`, sulla configurazione `config/setups_v18.json` (SHA-256 `{res['config_sha256']}`) fissata prima in `docs/PREREGISTRAZIONE_v18.md`. Holm su due ipotesi, alpha 0,05.", "",
         "| | Periodo | Misura | Valore | t | p | Esito |", "|---|---|---|---:|---:|---:|---|",
         f"| H1 {A['name']} | {A['months']} mesi dal 2010 | rendimento all'anno | {pct(A['year'])} | {num(A['t'])} | {A['p']:.3f} | {A['outcome']} |".replace("| 0.", "| 0,"),
         f"| H2 {B['name']} | 2006–2026 | giorno di fine mese meno giorno normale | {pct(B['diff'], 3)} | {num(B['t'])} | {B['p']:.3f} | {B['outcome']} |".replace("| 0.", "| 0,"), "",
         "## H1, momentum di trend", "",
         f"16 ETF di azioni, bond, materie prime e valute; long se l'ultimo anno è andato meglio dei T-bill, short se peggio, con il peso scelto per avere il 10% di volatilità per asset. "
         f"Dal 2010: {pct(A['year'])} l'anno sopra i T-bill, volatilità {pct(A['vol_year'], 1)}, mese peggiore {pct(A['worst'])}, mesi positivi {100 * A['share_up']:.0f}%, correlazione con SPY {num(A['corr_spy'])}.", ""]
    if A["before_2010"]["months"]:
        L += [f"Prima del 2010, con meno ETF (dal {A['before_2010']['from']}, solo descrittivo): {pct(A['before_2010']['year'])} l'anno.", ""]
    L += ["| Anno | " + " | ".join(A["by_year"]) + " |", "|---|" + "---:|" * len(A["by_year"]),
          "| Rendimento | " + " | ".join(pct(v, 1) for v in A["by_year"].values()) + " |", "",
          "## H2, effetto di fine mese", "",
          f"SPY in media {pct(B['mean_window'], 3)} al giorno nell'ultimo giorno del mese e nei primi tre ({B['days_window']} giorni), {pct(B['mean_other'], 3)} negli altri ({B['days_other']}). "
          f"Stando in SPY solo in quei giorni (T-bill negli altri) {pct(B['window_only_year'])} l'anno, contro {pct(B['always_year'])} tenendolo sempre; quei giorni, circa il 19% del tempo, danno il {100 * B['window_share_of_gain']:.0f}% del guadagno."]
    return "\n".join(L) + "\n"


def main(argv):
    cmd = argv[0] if argv else ""
    if cmd == "storico":
        r = storico("--confirm" in argv)
        print(json.dumps({k: {kk: vv for kk, vv in r[k].items() if kk != "by_year"} for k in ("H1", "H2")}, indent=1, ensure_ascii=False))
        return 0
    if cmd == "resoconto":
        REPORT.write_text(report(json.loads(RESULTS.read_text())))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
