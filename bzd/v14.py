"""Pre-registration v14 (docs/PREREGISTRAZIONE_v14.md): perpetual funding. H1 collecting it (long spot, short perp) against T-bills;
H2 extreme negative funding on ETH followed by a 24h long.

    python -m bzd.v14 storico --confirm    the test, once
    python -m bzd.v14 resoconto            rewrite docs/V14_STORICO.md from the saved results

Rules in config/setups_v14.json, whose SHA-256 is written in the pre-registration before the run.
"""
import hashlib, json, sys
from datetime import datetime, timezone

import numpy as np
import pandas as pd
from scipy import stats

from .history import root as hist_root
from .recorder import BASE

CONFIG = BASE / "config" / "setups_v14.json"
DOC = BASE / "docs" / "PREREGISTRAZIONE_v14.md"
RESULTS = BASE / "config" / "validation_v14_storico.json"
REPORT = BASE / "docs" / "V14_STORICO.md"
OTHERS = ["SOL", "BNB", "XRP", "DOGE", "ADA", "AVAX", "LINK"]


def load_config():
    return json.loads(CONFIG.read_text())


def config_hash():
    return hashlib.sha256(CONFIG.read_bytes()).hexdigest()


def until(cfg):
    return pd.Timestamp(cfg["data"]["until"])


def funding(coin, cfg, hl=False):
    """Funding rate per settlement, indexed by settlement time (UTC), up to the frozen end."""
    f = pd.read_csv(hist_root() / "crypto" / f"{'hl_' if hl else ''}{coin}_funding.csv.gz", parse_dates=["t"])
    f["t"] = f.t.dt.floor("h")
    s = f.drop_duplicates("t").set_index("t").funding.sort_index()
    return s[s.index <= until(cfg)]


def tbill_monthly():
    """Monthly T-bill return from DTB3 (annual %), average of the month's days, divided by 12."""
    d = pd.read_csv(hist_root() / "macro" / "DTB3.csv.gz")
    d.columns = ["t", "v"]
    s = pd.Series(pd.to_numeric(d.v, errors="coerce").values, index=pd.to_datetime(d.t, utc=True)).ffill()
    return s.groupby(s.index.tz_localize(None).to_period("M")).mean() / 100 / 12


def carry_monthly(coins, cfg, hl=False):
    """Monthly return on capital of the carry, equal notional per coin; the first and last (partial) months are dropped."""
    H = cfg["hypotheses"]["H1"]
    per = []
    for c in coins:
        f = funding(c, cfg, hl)
        per.append(f.groupby(f.index.tz_localize(None).to_period("M")).sum().iloc[1:-1].rename(c))
    m = pd.concat(per, axis=1).dropna()
    gross = m.mean(axis=1)
    return (gross - 0.002 / 12) / 1.25, m


def one_sided(x):
    x = np.asarray(x, float)
    if len(x) < 3:
        return float("nan"), float("nan")
    t = stats.ttest_1samp(x, 0).statistic
    return float(t), float(stats.t.sf(t, len(x) - 1))


def h1(cfg):
    ret, m = carry_monthly(cfg["hypotheses"]["H1"]["coins"], cfg)
    tb = tbill_monthly().reindex(ret.index).ffill()
    ex = ret - tb
    t, p = one_sided(ex)
    cum = ex.cumsum()
    by_year = ret.groupby(ret.index.year).sum()
    tb_year = tb.groupby(tb.index.year).sum()
    alone = {c: float(((m[c] - 0.002 / 12) / 1.25).mean() * 12) for c in m.columns}
    hlr, _ = carry_monthly(cfg["hypotheses"]["H1"]["coins"], cfg, hl=True)
    return {"events": int(len(ex)), "months": f"{ex.index[0]} → {ex.index[-1]}", "mean": float(ex.mean()), "t": t, "p": p,
            "yield_year": float(ret.mean() * 12), "tbill_year": float(tb.mean() * 12), "excess_year": float(ex.mean() * 12),
            "worst_month": float(ret.min()), "worst_month_at": str(ret.idxmin()), "negative_months": float((ret < 0).mean()),
            "max_drawdown_excess": float((cum - cum.cummax()).min()),
            "by_year": {str(y): {"carry": float(v), "tbill": float(tb_year.get(y, np.nan))} for y, v in by_year.items()},
            "alone_year": alone, "hyperliquid_year": float(hlr.mean() * 12) if len(hlr) else None,
            "hyperliquid_months": int(len(hlr))}


def prices(coin):
    """Close of each 4h bar, indexed by the bar's end time (a settlement time when it falls on 00, 08 or 16 UTC)."""
    c = pd.read_csv(hist_root() / "crypto" / f"{coin}_candles_4h.csv.gz", parse_dates=["t"])
    return pd.Series(c.close.values, index=c.t + pd.Timedelta(hours=4)).sort_index()


def extreme_events(coin, cfg, side=-1):
    """24h log returns after extreme funding (side -1: below 0 and the 10th percentile; +1: above 0 and the 90th, traded short)."""
    f = funding(coin, cfg)
    q = f.rolling(540).quantile(0.1 if side < 0 else 0.9).shift(1)
    px = prices(coin)
    fwd = np.log(px.shift(-6) / px)                 # 6 bars of 4h = 24h
    fwd = fwd[fwd.index.isin(f.index)].dropna()
    base = float(fwd.mean())
    ev = f[(f < 0) & (f < q)] if side < 0 else f[(f > 0) & (f > q)]
    out, busy = [], None
    for t in ev.index:
        if t not in fwd.index or (busy is not None and t < busy):
            continue
        r = float(fwd[t]) * (-side)                 # long after negative, short after positive
        out.append({"coin": coin, "t": t, "ret": r, "excess": r - base * (-side)})
        busy = t + pd.Timedelta(hours=24)
    return pd.DataFrame(out, columns=["coin", "t", "ret", "excess"]), base


def h2_summary(df):
    t, p = one_sided(df.excess)
    return {"events": int(len(df)), "mean": float(df.excess.mean()) if len(df) else None, "mean_raw": float(df.ret.mean()) if len(df) else None,
            "mean_net": float(df.ret.mean() - 0.001) if len(df) else None, "hit_rate": float((df.ret > 0).mean()) if len(df) else None, "t": t, "p": p}


def h2(cfg):
    e, base = extreme_events("ETH", cfg)
    out = {**h2_summary(e), "baseline_24h": base}
    btc, _ = extreme_events("BTC", cfg)
    oth = pd.concat([extreme_events(c, cfg)[0] for c in OTHERS], ignore_index=True)
    pos = pd.concat([extreme_events(c, cfg, +1)[0] for c in ["BTC", "ETH"]], ignore_index=True)
    return out, {"BTC_replica": h2_summary(btc), "other_7": h2_summary(oth), "positive_short_btc_eth": h2_summary(pos)}


def holm(res, alpha, min_events):
    order = sorted([k for k in res if res[k]["events"] >= min_events and res[k]["p"] == res[k]["p"]], key=lambda k: res[k]["p"])
    still = True
    for i, k in enumerate(order):
        th = alpha / (len(order) - i)
        res[k]["holm_threshold"] = th
        still = still and res[k]["p"] <= th
        res[k]["outcome"] = "supportata" if still else "non supportata"
    for k in res:
        res[k].setdefault("outcome", "non informativa")
    return res


def run(confirm=False):
    cfg, h = load_config(), config_hash()
    if h not in DOC.read_text():
        raise SystemExit("lo SHA della configurazione non è nella pre-registrazione: niente test")
    if RESULTS.exists():
        raise SystemExit("v14 è già stato eseguito: si fa una volta sola")
    if not confirm:
        raise SystemExit("aggiungi --confirm: il test si fa una volta sola")
    r2, d2 = h2(cfg)
    res = holm({"H1": h1(cfg), "H2": r2}, 0.05, cfg["min_events"])
    out = {"config_sha256": h, "run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "results": res, "descriptive_h2": d2}
    RESULTS.write_text(json.dumps(out, indent=1, ensure_ascii=False, default=str))
    REPORT.write_text(report(out))
    return out


def pct(x, d=2):
    return "–" if x is None or x != x else f"{100 * x:+.{d}f}%".replace(".", ",").replace("-", "−")


def num(x, d=2):
    return "–" if x is None or x != x else f"{x:+.{d}f}".replace(".", ",").replace("-", "−")


def pval(x):
    return "–" if x is None or x != x else f"{x:.3f}".replace(".", ",")


def report(res):
    A, B, D = res["results"]["H1"], res["results"]["H2"], res["descriptive_h2"]
    L = ["# v14: il funding dei perpetui cripto, sulla storia", "",
         f"Eseguito una volta sola il {res['run_at'][:10]} con `python -m bzd.v14 storico --confirm`, sulla configurazione `config/setups_v14.json` (SHA-256 `{res['config_sha256']}`) fissata prima in `docs/PREREGISTRAZIONE_v14.md`.", "",
         "| | Ipotesi | Casi | Medio | t | p | Esito |", "|---|---|---:|---:|---:|---:|---|",
         f"| H1 | Cash and carry BTC + ETH, oltre il T-bill (al mese) | {A['events']} mesi | {pct(A['mean'], 3)} | {num(A['t'])} | {pval(A['p'])} | {A['outcome']} |",
         f"| H2 | ETH, funding molto negativo → long 24 ore, oltre il normale | {B['events']} | {pct(B['mean'])} | {num(B['t'])} | {pval(B['p'])} | {B['outcome']} |", "",
         "## H1, cash and carry", "",
         f"Mesi {A['months']}. Sul capitale (nozionale più 25% di margine), con i costi: **{pct(A['yield_year'])} l'anno**, contro {pct(A['tbill_year'])} dei T-bill: "
         f"{pct(A['excess_year'])} l'anno in più. Mese peggiore {pct(A['worst_month'])} ({A['worst_month_at']}); mesi in perdita {pct(A['negative_months'], 0).lstrip('+')}; "
         f"calo massimo rispetto ai T-bill {pct(A['max_drawdown_excess'])}.", "",
         "| Anno | Carry | T-bill |", "|---|---:|---:|"]
    L += [f"| {y} | {pct(v['carry'])} | {pct(v['tbill'])} |" for y, v in A["by_year"].items()]
    L += ["", f"Da soli, all'anno sul capitale: " + ", ".join(f"{c} {pct(v)}" for c, v in A["alone_year"].items())
          + f". Con il funding di Hyperliquid ({A['hyperliquid_months']} mesi dal 2023): {pct(A['hyperliquid_year'])} l'anno.", "",
          "## H2, funding molto negativo", "",
          f"ETH: {B['events']} eventi, rendimento a 24 ore {pct(B['mean_raw'])} (netto {pct(B['mean_net'])}) contro {pct(B['baseline_24h'], 3)} di un regolamento qualsiasi; vinti {pct(B['hit_rate'], 0).lstrip('+')}.", "",
          "| Descrittivo | Eventi | Oltre il normale | Grezzo | Netto | t |", "|---|---:|---:|---:|---:|---:|"]
    names = {"BTC_replica": "BTC (replica del lavoro)", "other_7": "Altre 7 monete", "positive_short_btc_eth": "Funding molto positivo → short, BTC + ETH"}
    L += [f"| {names[k]} | {x['events']} | {pct(x['mean'])} | {pct(x['mean_raw'])} | {pct(x['mean_net'])} | {num(x['t'])} |" for k, x in D.items()]
    return "\n".join(L) + "\n"


def main(argv):
    cmd = argv[0] if argv else ""
    if cmd == "storico":
        r = run("--confirm" in argv)["results"]
        for k, x in r.items():
            print(k, x["outcome"], x["events"], x["mean"], x["p"])
        return 0
    if cmd == "resoconto":
        REPORT.write_text(report(json.loads(RESULTS.read_text())))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
