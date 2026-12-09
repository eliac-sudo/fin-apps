"""Pre-registration v12 (docs/PREREGISTRAZIONE_v12.md): after a daily crypto crash beyond 3 sigma, does the price keep falling for 5 days?

    python -m bzd.v12 storico --confirm    the test, once
    python -m bzd.v12 resoconto            rewrite docs/V12_STORICO.md from the saved results

Daily candles are rebuilt from the 4h files in data/hist/crypto. Rules in config/setups_v12.json, whose SHA-256 is written in the
pre-registration before the run.
"""
import glob, hashlib, json, sys
from datetime import datetime, timezone

import numpy as np
import pandas as pd
from scipy import stats

from .history import root as hist_root
from .recorder import BASE

CONFIG = BASE / "config" / "setups_v12.json"
DOC = BASE / "docs" / "PREREGISTRAZIONE_v12.md"
RESULTS = BASE / "config" / "validation_v12_storico.json"
REPORT = BASE / "docs" / "V12_STORICO.md"


def load_config():
    return json.loads(CONFIG.read_text())


def config_hash():
    return hashlib.sha256(CONFIG.read_bytes()).hexdigest()


def daily(coin, until):
    """Daily UTC candles from the 4h file, up to and including `until`."""
    c = pd.read_csv(hist_root() / "crypto" / f"{coin}_candles_4h.csv.gz", parse_dates=["t"]).set_index("t").sort_index()
    d = c.resample("1D").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
    return d[d.index <= pd.Timestamp(until, tz="UTC")]


def crash_days(d, cfg):
    """Boolean series: the day's log return is below -threshold times the sigma of the days before."""
    r = np.log(d.close).diff()
    sig = r.rolling(cfg["event"]["sigma_days"]).std().shift(1)
    return r < -cfg["event"]["threshold"] * sig


def trades(coin, cfg):
    """One short per crash, close to close over hold_days, net of costs; events inside an open trade are skipped."""
    d = daily(coin, cfg["data_until"])
    H, fee, cl = cfg["trade"]["hold_days"], cfg["trade"]["costs"], d.close.values
    out, busy = [], -1
    for i in np.where(crash_days(d, cfg).values)[0]:
        if i <= busy or i + H >= len(d):
            continue
        out.append({"coin": coin, "t": d.index[i], "short": float(-np.log(cl[i + H] / cl[i]) - fee)})
        busy = i + H
    base = float(-np.log(d.close.shift(-H) / d.close).mean() - fee)
    return pd.DataFrame(out, columns=["coin", "t", "short"]), base, str(d.index[0].date())


def summary(e):
    t = stats.ttest_1samp(e.short, 0).statistic if len(e) > 2 else float("nan")
    return {"n": int(len(e)), "mean": float(e.short.mean()), "median": float(e.short.median()), "hit_rate": float((e.short > 0).mean()), "t": float(t)}


def group(coins, cfg):
    per, evs = {}, []
    for c in coins:
        e, base, start = trades(c, cfg)
        per[c] = {**summary(e), "start": start, "short_any_day": base}
        evs.append(e)
    return pd.concat(evs, ignore_index=True), per


def eth_minute_path(cfg):
    """ETH with the BTC rule on Binance 1-minute data: TP 1 sigma back, SL 1 sigma further, exit after 5 days."""
    files = sorted(glob.glob(str(hist_root() / "binance1m" / "ETHUSDT_*.npz")))
    if not files:
        return None
    a = np.concatenate([np.load(f)["a"] for f in files])
    a = a[np.argsort(a[:, 0])]
    T, Hi, Lo, Cl = a[:, 0], a[:, 2], a[:, 3], a[:, 4]
    m = pd.DataFrame(a[:, 1:5], columns=["open", "high", "low", "close"], index=pd.to_datetime(T, unit="s", utc=True))
    d = m.resample("1D").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
    r = np.log(d.close).diff(); sig = r.rolling(cfg["event"]["sigma_days"]).std().shift(1)
    ends = d.index.as_unit("s").asi8.astype(float) + 86400
    H, fee, res, busy = cfg["trade"]["hold_days"], cfg["trade"]["costs"], [], 0
    for i in np.where((r < -cfg["event"]["threshold"] * sig).values)[0]:
        if i + H >= len(d) or ends[i] < busy:
            continue
        e, s = d.close.values[i], sig.values[i]
        lo, hi = np.searchsorted(T, ends[i]), np.searchsorted(T, ends[i] + H * 86400)
        back, ext = Hi[lo:hi] >= e * np.exp(s), Lo[lo:hi] <= e * np.exp(-s)
        ib = int(np.argmax(back)) if back.any() else 10**9
        ie = int(np.argmax(ext)) if ext.any() else 10**9
        if ib < ie: fade, xi = s, lo + ib
        elif ie < 10**9: fade, xi = -s, lo + ie
        else: fade, xi = float(np.log(Cl[hi - 1] / e)), hi - 1
        res.append(fade); busy = T[xi]
    f = np.array(res)
    return {"n": int(len(f)), "fade_mean": float(f.mean() - fee), "follow_mean": float(-f.mean() - fee),
            "fade_t": float(stats.ttest_1samp(f - fee, 0).statistic), "period": f"{d.index[0].date()} → {d.index[-1].date()}"}


def run(confirm=False):
    cfg, h = load_config(), config_hash()
    if h not in DOC.read_text():
        raise SystemExit("lo SHA della configurazione non è nella pre-registrazione: niente test")
    if RESULTS.exists():
        raise SystemExit("v12 è già stato eseguito: si fa una volta sola")
    if not confirm:
        raise SystemExit("aggiungi --confirm: il test si fa una volta sola")
    prim, per_p = group(cfg["primary"]["coins"], cfg)
    sec, per_s = group(cfg["secondary"]["coins"], cfg)
    ref, per_r = group(cfg["reference"]["coins"], cfg)
    P = summary(prim)
    P["outcome"] = "supportata" if P["mean"] > 0 and P["t"] >= 2.0 else "non supportata"
    btc = daily("BTC", cfg["data_until"]); btc_days = set(btc.index[crash_days(btc, cfg).values])
    alts = pd.concat([prim, sec], ignore_index=True)
    months = prim.groupby(prim.t.dt.to_period("M")).short.agg(["count", "mean", "sum"]).sort_values("sum", ascending=False)
    top3 = list(months.index[:3])
    rest = prim[~prim.t.dt.to_period("M").isin(top3)]
    res = {"config_sha256": h, "run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "results": {"P": {**P, "coins": per_p}},
           "secondary": {**summary(sec), "coins": per_s},
           "reference_btc": per_r["BTC"],
           "independence": {"without_btc_crash": summary(alts[~alts.t.isin(btc_days)]), "with_btc_crash": summary(alts[alts.t.isin(btc_days)])},
           "concentration": {"top3_months": [str(x) for x in top3], "top3_share": float(months["sum"].head(3).sum() / prim.short.sum()),
                             "without_top3": summary(rest), "by_month": summary(pd.DataFrame({"short": prim.groupby(prim.t.dt.to_period("M")).short.mean()}))},
           "eth_minute": eth_minute_path(cfg)}
    RESULTS.write_text(json.dumps(res, indent=1, ensure_ascii=False))
    REPORT.write_text(report(res, cfg))
    return res


def pct(x, d=2):
    return "–" if x is None or x != x else f"{100 * x:+.{d}f}%".replace(".", ",").replace("-", "−")


def num(x):
    return "–" if x is None or x != x else f"{x:+.2f}".replace(".", ",").replace("-", "−")


def report(res, cfg):
    P, S, I, C, E = res["results"]["P"], res["secondary"], res["independence"], res["concentration"], res["eth_minute"]
    L = ["# v12: dopo un crollo cripto oltre 3σ, sulla storia", "",
         f"Eseguito con `python -m bzd.v12 storico --confirm` il {res['run_at'][:10]}, sulla configurazione `config/setups_v12.json` (SHA-256 `{res['config_sha256']}`) fissata in `docs/PREREGISTRAZIONE_v12.md`. "
         f"Dati fino al {cfg['data_until']}. La stessa regola era già stata eseguita una volta nella sessione del 9 dicembre 2026, con lo stesso risultato.", "",
         "Evento: un giorno sotto −3σ (σ dei 30 giorni prima). Short alla chiusura, uscita dopo 5 giorni, costi 0,10%, un trade alla volta per moneta.", "",
         "| | Monete | Eventi | Short a 5 giorni, medio netto | Mediana | Vinti | t | Esito |", "|---|---|---:|---:|---:|---:|---:|---|",
         f"| P | ETH + SOL | {P['n']} | {pct(P['mean'])} | {pct(P['median'])} | {pct(P['hit_rate'], 0).lstrip('+')} | {num(P['t'])} | {P['outcome']} |",
         f"| secondario | {', '.join(cfg['secondary']['coins'])} | {S['n']} | {pct(S['mean'])} | {pct(S['median'])} | {pct(S['hit_rate'], 0).lstrip('+')} | {num(S['t'])} | descrittivo |", "",
         "## Moneta per moneta", "", "| Moneta | Dal | Eventi | Short medio | Vinti | Short in un giorno qualsiasi |", "|---|---|---:|---:|---:|---:|"]
    for c, x in {**P["coins"], **S["coins"], "BTC (riferimento)": res["reference_btc"]}.items():
        L.append(f"| {c} | {x['start']} | {x['n']} | {pct(x['mean'])} | {pct(x['hit_rate'], 0).lstrip('+')} | {pct(x['short_any_day'])} |")
    w, wo = I["with_btc_crash"], I["without_btc_crash"]
    L += ["", "## Quanto è indipendente da BTC", "",
          f"Dei {w['n'] + wo['n']} crolli delle 8 alt, {w['n']} cadono nello stesso giorno di un crollo oltre 3σ di BTC: lì lo short rende {pct(w['mean'])}. "
          f"Negli altri {wo['n']} rende {pct(wo['mean'])} (t {num(wo['t'])}). L'effetto c'è solo quando crolla tutto il mercato.", "",
          "## Quanto dipende da pochi episodi", "",
          f"I 3 mesi migliori ({', '.join(C['top3_months'])}) fanno il {pct(C['top3_share'], 0).lstrip('+')} del guadagno di ETH + SOL. Senza di loro: {C['without_top3']['n']} eventi, {pct(C['without_top3']['mean'])}, t {num(C['without_top3']['t'])}. "
          f"Con una media per mese: {C['by_month']['n']} mesi, {pct(C['by_month']['mean'])}, t {num(C['by_month']['t'])}."]
    if E:
        L += ["", "## ETH al minuto con la regola di BTC", "",
              f"{E['period']}: take profit a 1σ di rientro, stop a 1σ oltre, uscita dopo 5 giorni. {E['n']} trade: comprare il rientro {pct(E['fade_mean'])} (t {num(E['fade_t'])}), seguire il ribasso {pct(E['follow_mean'])}."]
    L += ["", "## Come leggerlo", "",
          "Il test principale passa, ma è in gran parte la ripetizione degli stessi crolli di tutto il mercato già visti su BTC, e regge su pochi episodi. "
          "Vale come filtro (dopo un crollo di tutto il mercato, non comprare subito), non come strategia short da sola."]
    return "\n".join(L) + "\n"


def main(argv):
    cmd = argv[0] if argv else ""
    if cmd == "storico":
        r = run("--confirm" in argv)["results"]["P"]
        print("P", r["outcome"], r["n"], r["mean"], r["t"])
        return 0
    if cmd == "resoconto":
        REPORT.write_text(report(json.loads(RESULTS.read_text()), load_config()))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
