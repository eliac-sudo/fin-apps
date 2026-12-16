"""Statistical reviewer, step two: rebuild the series of the historical tests that held, with their frozen rules, and test them harder.

    python -m bzd.revisione_serie          # all; writes data/revisore/serie.json and the section in docs/REVISIONE_SERIE.md
    python -m bzd.revisione_serie v22      # one test

The frozen result files keep only summaries. Here each test's own code (bzd/vNN.py) rebuilds the series it was judged on, from the data
already on disk, without writing anything of the test's own and without changing its verdict. First check: the rebuilt t must match the
frozen t, or the series is not the one that was judged. Then, on the same series:
- Newey-West t (Newey and West 1987), robust to autocorrelation from overlapping positions;
- stationary block bootstrap p (Politis and Romano 1994) with the block length of Politis and White (2004), as coded in the `arch`
  package by Kevin Sheppard (NCSA licence, arch/bootstrap/base.py, _single_optimal_block), rewritten here because pip is not allowed;
- probabilistic and deflated Sharpe ratio and minimum track record (Bailey and López de Prado 2012, 2014), with N = the programme's
  hypotheses from bzd/revisore.py; the variance of the trials' Sharpe ratios is not known, so the null value 1/(T-1) is used;
- first half against second half (decay after discovery, as in McLean and Pontiff 2016) and the mean without the 10 best events.
"""
import json, math, sys
from datetime import datetime, timezone

import numpy as np
import pandas as pd
from scipy import stats

from .recorder import BASE
from . import revisore as R

OUT = BASE / "data" / "revisore" / "serie.json"
DOC = BASE / "docs" / "REVISIONE_SERIE.md"
EMC = 0.5772156649  # Euler-Mascheroni, as in Bailey and López de Prado (2014), Snippet 1
REPS, SEED = 10000, 26


# ---- statistics

def optimal_block(x):
    """Politis and White (2004) with the Patton, Politis and White (2009) correction, stationary bootstrap. Port of arch's
    _single_optimal_block (Kevin Sheppard, NCSA licence)."""
    x = np.asarray(x, float)
    n = len(x)
    if n < 11:
        return 1.0
    _, e = np.frexp(np.max(np.abs(x)))
    eps = np.ldexp(x, -e)
    eps = eps - eps.mean()
    b_max = np.ceil(min(3 * np.sqrt(n), n / 3))
    kn = max(5, int(np.log10(n)))
    m_max = int(np.ceil(np.sqrt(n))) + kn
    cv = 2 * np.sqrt(np.log10(n) / n)
    acv, ac = np.zeros(m_max + 1), np.zeros(m_max + 1)
    opt_m = None
    for i in range(m_max + 1):
        v1 = eps[i + 1:] @ eps[i + 1:]
        v2 = eps[:-(i + 1)] @ eps[:-(i + 1)]
        cp = eps[i:] @ eps[:n - i]
        acv[i] = cp / n
        ac[i] = abs(cp) / np.sqrt(v1 * v2)
        if i >= kn and opt_m is None and np.all(ac[i - kn:i] < cv):
            opt_m = i - kn
    m = min(2 * max(opt_m, 1) if opt_m is not None else m_max, m_max)
    g, lr = 0.0, acv[0]
    for k in range(1, m + 1):
        lam = 1 if k / m <= 0.5 else 2 * (1 - k / m)
        g += 2 * lam * k * acv[k]
        lr += 2 * lam * acv[k]
    b = ((2 * g ** 2) / (2 * lr ** 2)) ** (1 / 3) * n ** (1 / 3)
    return float(max(1.0, min(b, b_max)))


def stationary_indices(n, block, rng):
    """Politis and Romano (1994): blocks start at random and have geometric lengths with mean `block`, wrapping around."""
    idx = np.empty(n, int)
    idx[0] = rng.integers(n)
    new = rng.random(n) < 1 / block
    starts = rng.integers(n, size=n)
    for i in range(1, n):
        idx[i] = starts[i] if new[i] else (idx[i - 1] + 1) % n
    return idx


def bootstrap_p(x, block, reps=REPS, seed=SEED):
    """One-sided p of mean > 0: share of bootstrap means of the centred series at least as large as the observed mean."""
    x = np.asarray(x, float)
    rng = np.random.default_rng(seed)
    c = x - x.mean()
    means = np.array([c[stationary_indices(len(x), block, rng)].mean() for _ in range(reps)])
    return float((1 + (means >= x.mean()).sum()) / (reps + 1))


def newey_west_t(x, lags=None):
    """t of the mean with the Newey and West (1987) variance; lags floor(4 (n/100)^(2/9)) unless given."""
    x = np.asarray(x, float)
    n = len(x)
    lags = int(np.floor(4 * (n / 100) ** (2 / 9))) if lags is None else lags
    e = x - x.mean()
    s = e @ e / n
    for k in range(1, lags + 1):
        s += 2 * (1 - k / (lags + 1)) * (e[k:] @ e[:-k]) / n
    return float(x.mean() / math.sqrt(s / n)), lags


def psr(sr, ref, t, skew, kurt):
    """Probabilistic Sharpe ratio (Bailey and López de Prado 2012); kurt is raw kurtosis (3 for a normal)."""
    return float(stats.norm.cdf((sr - ref) * math.sqrt(t - 1) / math.sqrt(max(1 - skew * sr + (kurt - 1) / 4 * sr ** 2, 1e-12))))


def min_trl(sr, ref, skew, kurt, prob=0.95):
    if sr <= ref:
        return None
    return float(1 + (1 - skew * sr + (kurt - 1) / 4 * sr ** 2) * (stats.norm.ppf(prob) / (sr - ref)) ** 2)


def exp_max_sr(var, n_trials):
    """Expected maximum Sharpe ratio of n_trials under the null (Bailey and López de Prado 2014, getExpMaxSR with mu=0)."""
    return math.sqrt(var) * ((1 - EMC) * stats.norm.ppf(1 - 1 / n_trials) + EMC * stats.norm.ppf(1 - 1 / (n_trials * math.e)))


def robust(x, n_trials, events=None):
    """All the step-two checks on one series (one value per unit the test ran on: month, week...)."""
    x = np.asarray(x, float)
    n = len(x)
    t_cl = float(stats.ttest_1samp(x, 0).statistic)
    t_nw, lags = newey_west_t(x)
    block = optimal_block(x)
    sr = float(x.mean() / x.std(ddof=1))
    sk, ku = float(stats.skew(x)), float(stats.kurtosis(x, fisher=False))
    sr0 = {k: exp_max_sr(1 / (n - 1), v) for k, v in n_trials.items()}
    half = n // 2
    a, b = x[:half], x[half:]
    out = {"n": n, "mean": float(x.mean()), "t": t_cl, "p": float(stats.t.sf(t_cl, n - 1)),
           "t_newey_west": t_nw, "p_newey_west": float(stats.norm.sf(t_nw)), "lags": lags,
           "block": block, "p_bootstrap": bootstrap_p(x, block),
           "sharpe": sr, "skew": sk, "kurtosis": ku, "psr0": psr(sr, 0, n, sk, ku), "min_trl": min_trl(sr, 0, sk, ku),
           "dsr": {k: psr(sr, v, n, sk, ku) for k, v in sr0.items()}, "sr0": sr0,
           "first_half": {"n": len(a), "mean": float(a.mean()), "t": float(stats.ttest_1samp(a, 0).statistic) if len(a) > 2 else None},
           "second_half": {"n": len(b), "mean": float(b.mean()), "t": float(stats.ttest_1samp(b, 0).statistic) if len(b) > 2 else None}}
    if events is not None and len(events) > 20:
        e = np.sort(np.asarray(events, float))
        out["events"] = int(len(e))
        out["mean_event"] = float(e.mean())
        out["mean_without_best10"] = float(e[:-10].mean())
    return out


# ---- rebuilding each test's series with its own code

def v22():
    from . import v22 as V
    syms = V.universe()
    btc_months = [m for m in V.months_of("BTCUSDT", "klines") if m >= "2020-12"]
    btc = V.opens("BTCUSDT", btc_months)
    f_btc = V.funding("BTCUSDT", [m for m in V.months_of("BTCUSDT", "fundingRate") if m >= "2020-12"])
    first, last = pd.Timestamp(V.WINDOWS["H1"][0], tz="UTC"), pd.Timestamp(V.WINDOWS["H1"][1], tz="UTC")
    ev = []
    for s in syms:
        km = V.months_of(s, "klines")
        if not km or not (V.WINDOWS["H1"][0][:7] <= km[0] <= V.WINDOWS["H1"][1][:7]):
            continue
        o = V.opens(s, [m for m in V.next_months(km[0]) if m in km])
        if o.empty:
            continue
        fm = set(V.months_of(s, "fundingRate"))
        e = V.event(s, o, btc, V.funding(s, [m for m in V.next_months(km[0]) if m in fm]), f_btc, first, last)
        if e:
            ev.append(e)
    d = pd.DataFrame(ev)
    out = {}
    for h, (a, b) in V.WINDOWS.items():
        w = d[(d.listed >= a) & (d.listed <= b)]
        out[f"v22/{h}"] = (w.groupby("month").total.mean().sort_index(), w.total, "mesi")
    return out


def v23():
    from . import v23 as V
    d, _ = V.bybit_events(lambda *a, **k: None)
    bn, bn_listed = V.binance_events(lambda *a, **k: None)
    d["on_binance"] = d.apply(lambda r: V.on_binance(r, bn_listed), axis=1)
    return {"v23/H1": (d.groupby("month").total.mean().sort_index(), d.total, "mesi"),
            "v23/H2": (d[~d.on_binance].groupby("month").total.mean().sort_index(), d[~d.on_binance].total, "mesi")}


def v14():
    from . import v14 as V
    cfg = V.load_config()
    ret, _ = V.carry_monthly(cfg["hypotheses"]["H1"]["coins"], cfg)
    ex = ret - V.tbill_monthly().reindex(ret.index).ffill()
    return {"v14/results/H1": (ex.sort_index(), None, "mesi")}


def v16():
    from . import v16 as V
    cfg = V.load_config()
    data = V.collect(cfg, lambda *a, **k: None)
    end = pd.Timestamp(cfg["end"][:10])
    tb = V.tbill_daily(pd.date_range("2025-06-01", cfg["end"][:10], freq="D", tz="UTC"))
    wk = {}
    for n, (t, kind, f, c, u) in data.items():
        start = (f.index[0] + pd.Timedelta(days=7)).tz_localize(None).normalize()
        d = V.daily(f, c, u, tb, start, end)
        if len(d) < 5 or float(d.gap.median()) > V.GUARD or kind != "stock":
            continue
        wk[n] = V.weekly(d)
    basket = pd.concat({n: w[["excess"]] for n, w in wk.items()}).groupby(level=[1, 2]).mean().excess.sort_index()
    return {"v16/H2": (basket, None, "settimane")}


def v4():
    from . import v4 as V
    from .exits import assign_clusters
    cfg = V.load_config()
    rows, _ = V.collect(cfg)
    out = {}
    for k in ("N1", "N2"):
        df = pd.DataFrame(rows[k], columns=["class", "market", "trigger", "net", "excess"])
        df = df.assign(cluster=assign_clusters(df.trigger, cfg["test"]["merge_days"]))
        g = df.groupby("cluster").agg(first=("trigger", "min"), excess=("excess", "mean")).sort_values("first")
        out[f"v4/results/{k}"] = (g.set_index("first").excess, df.excess, "gruppi di eventi")
    return out


BUILDERS = {"v22": v22, "v23": v23, "v14": v14, "v16": v16, "v4": v4}
NOT_SERIES = {"v9": "correlazioni e mediane fra trader in una sola finestra: non è una serie di rendimenti nel tempo, Sharpe e bootstrap a blocchi non si applicano"}


def verdict(r, frozen_t):
    """Second opinion on the rebuilt series."""
    notes = []
    if frozen_t is not None and abs(r["t"] - frozen_t) > 0.02 * max(1, abs(frozen_t)):
        return "serie diversa", [f"t ricostruito {r['t']:.2f} contro {frozen_t:.2f} congelato: non è la stessa serie"]
    if r["p_newey_west"] > 0.05:
        notes.append(f"con Newey-West t {r['t_newey_west']:.2f}: non regge")
    if r["p_bootstrap"] > 0.05:
        notes.append(f"bootstrap a blocchi p {r['p_bootstrap']:.3f}: non regge")
    worst_dsr = min(r["dsr"].values())
    if worst_dsr < 0.95:
        notes.append(f"Sharpe deflazionato {worst_dsr:.2f} sotto 0,95 con tutte le prove del programma")
    if r["second_half"]["mean"] < 0.5 * r["first_half"]["mean"]:
        notes.append(f"seconda metà {100 * r['second_half']['mean']:+.1f}% contro {100 * r['first_half']['mean']:+.1f}% della prima: in calo")
    if r.get("mean_without_best10") is not None and r["mean_without_best10"] <= 0:
        notes.append("senza i 10 casi migliori la media non è più positiva")
    hard = [x for x in notes if "in calo" not in x]
    return ("regge" if not hard else "con riserva" if len(hard) == 1 else "non più"), notes


def run(only=None, now=None):
    now = now or datetime.now(timezone.utc)
    reg = R.review(R.collect())
    s = R.summary(reg)
    frozen = {r["id"]: r["t"] for r in reg}
    n_trials = {"ipotesi confermative": s["confirmatory"], "tutte le prove": s["hypotheses"]}
    old = json.loads(OUT.read_text())["tests"] if OUT.exists() else {}
    tests = dict(old)
    for v, build in BUILDERS.items():
        if only and v != only:
            continue
        for hid, (series, events, unit) in build().items():
            r = robust(series.values, n_trials, None if events is None else events.values)
            r["unit"], r["from"], r["to"] = unit, str(series.index[0]), str(series.index[-1])
            r["frozen_t"] = frozen.get(hid)
            r["review"], r["notes"] = verdict(r, r["frozen_t"])
            tests[hid] = r
    res = {"run_at": now.isoformat(timespec="seconds"), "n_trials": n_trials, "tests": tests, "not_series": NOT_SERIES}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, indent=1, ensure_ascii=False))
    DOC.write_text(markdown(res))
    return res


def markdown(res):
    out = ["# Revisione statistica, passo due: le serie dei test che reggono", "",
           f"Calcolata il {res['run_at'][:10]} da `python -m bzd.revisione_serie`. Ogni serie è ricostruita con il codice del test e i dati già "
           "sul server; prima si controlla che il t ricostruito sia quello congelato. Fonti dei controlli in `docs/letteratura/revisore/PROGETTO.md`. "
           f"Prove contate nel programma: {res['n_trials']['ipotesi confermative']} ipotesi confermative, {res['n_trials']['tutte le prove']} in tutto.", "",
           "| Test | Unità | t (congelato) | t Newey-West | p bootstrap a blocchi | Sharpe deflazionato (101 / tutte) | Prima metà → seconda | Senza i 10 migliori | Parere | Note |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for hid, r in sorted(res["tests"].items()):
        d = list(r["dsr"].values())
        wb = f"{100 * r['mean_without_best10']:+.1f}%" if r.get("mean_without_best10") is not None else "–"
        ft = f" ({r['frozen_t']:.2f})" if r.get("frozen_t") is not None else ""
        out.append(f"| {hid} | {r['n']} {r['unit']} | {r['t']:.2f}{ft} | {r['t_newey_west']:.2f} | {r['p_bootstrap']:.4f} (blocco {r['block']:.1f}) | "
                   f"{d[0]:.3f} / {d[1]:.3f} | {100 * r['first_half']['mean']:+.2f}% → {100 * r['second_half']['mean']:+.2f}% | {wb} | "
                   f"**{r['review']}** | {'; '.join(r['notes']) or '–'} |")
    out += ["", "Medie per unità (mese o settimana). Lo Sharpe deflazionato usa come varianza degli Sharpe delle prove il valore sotto l'ipotesi "
            "nulla, 1/(T−1): non abbiamo gli Sharpe di tutte le prove. Sopra 0,95 vuol dire che il risultato regge anche contando quante idee "
            "abbiamo provato.", "", "## Non ricostruiti", ""]
    out += [f"- **{k}**: {v}." for k, v in res["not_series"].items()]
    return "\n".join(out) + "\n"


def main(argv):
    res = run(argv[0] if argv else None)
    for hid, r in sorted(res["tests"].items()):
        print(f"{hid:16} t {r['t']:.2f} (congelato {r['frozen_t']}) NW {r['t_newey_west']:.2f} boot {r['p_bootstrap']:.4f} "
              f"DSR {[round(v, 3) for v in r['dsr'].values()]} → {r['review']}: {'; '.join(r['notes'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
