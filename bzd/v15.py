"""Pre-registration v15 (docs/PREREGISTRAZIONE_v15.md): the funding carry held only when the last 7 days paid more than T-bills.

    python -m bzd.v15 storico --confirm     H1 on Binance history, once
    python -m bzd.v15 stato                 H2 so far: days counted and share of days open, no returns
    python -m bzd.v15 giudizio --confirm    H2 on Hyperliquid from 2026-12-10, once, on or after 2027-06-10

Rules in config/setups_v15.json, whose SHA-256 is written in the pre-registration.
"""
import hashlib, json, os, sys, time, urllib.request
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from . import v14
from .history import root as hist_root
from .recorder import BASE

CONFIG = BASE / "config" / "setups_v15.json"
DOC = BASE / "docs" / "PREREGISTRAZIONE_v15.md"
RESULTS = BASE / "config" / "validation_v15_storico.json"
JUDGEMENT = BASE / "config" / "validation_v15_futuro.json"
REPORT = BASE / "docs" / "V15_STORICO.md"
COINS = ("BTC", "ETH")
LEV = 1.25
START_FWD = pd.Timestamp("2026-12-10", tz="UTC")


def load_config():
    return json.loads(CONFIG.read_text())


def config_hash():
    return hashlib.sha256(CONFIG.read_bytes()).hexdigest()


def check_frozen():
    if config_hash() not in DOC.read_text():
        raise SystemExit("lo SHA della configurazione non è nella pre-registrazione: niente test")


def data_dir():
    p = Path(os.environ.get("BZD_DATA", BASE / "data")) / "v15"
    p.mkdir(parents=True, exist_ok=True)
    return p


def tbill_daily(days):
    """Annual T-bill rate known before each day: DTB3 of the previous day or earlier."""
    d = pd.read_csv(hist_root() / "macro" / "DTB3.csv.gz")
    d.columns = ["t", "v"]
    s = pd.Series(pd.to_numeric(d.v, errors="coerce").values, index=pd.to_datetime(d.t, utc=True)).dropna() / 100
    return s.reindex(s.index.union(days)).ffill().shift(1).reindex(days).ffill()


def simulate(f, days, tb):
    """Daily returns on capital for one coin: filtered carry and always-on carry, plus the open flag and switches.
    A day D runs from D 00:00 (exclusive) to D+1 00:00 (inclusive) of settlement times; the decision at D 00:00 uses (D-7d, D]."""
    idx, cum = f.index, np.r_[0.0, f.cumsum().values]
    at = lambda ts: cum[idx.searchsorted(ts, side="right")]
    flt, alw, opened, switches, state = [], [], [], 0, False
    for D in days:
        look = at(D) - at(D - pd.Timedelta(days=7))
        want = look * 365 / 7 / LEV > tb[D]
        day_f = at(D + pd.Timedelta(days=1)) - at(D)
        cost = 0.001 / LEV if want != state else 0.0
        switches += want != state
        state = want
        flt.append((day_f / LEV if state else tb[D] / 365) - cost)
        alw.append(day_f / LEV - 0.002 / 365 / LEV)
        opened.append(state)
    return pd.DataFrame({"filtered": flt, "always": alw, "open": opened}, index=days), switches


def portfolio(series, days):
    tb = tbill_daily(days)
    per, sw = {}, {}
    for c, f in series.items():
        per[c], sw[c] = simulate(f, days, tb)
    p = pd.DataFrame({k: sum(per[c][k] for c in per) / len(per) for k in ("filtered", "always")}, index=days)
    p["tbill"] = tb / 365
    p["open_share"] = sum(per[c]["open"].astype(float) for c in per) / len(per)
    return p, sw


def one_sided(x):
    x = np.asarray(x, float)
    t = stats.ttest_1samp(x, 0).statistic
    return float(t), float(stats.t.sf(t, len(x) - 1))


def storico(confirm=False):
    cfg = load_config()
    check_frozen()
    if RESULTS.exists():
        raise SystemExit("v15 H1 è già stato eseguito: si fa una volta sola")
    if not confirm:
        raise SystemExit("aggiungi --confirm: il test si fa una volta sola")
    c14 = v14.load_config()
    series = {c: v14.funding(c, c14) for c in COINS}
    days = pd.date_range("2019-12-01", "2026-11-30", freq="D", tz="UTC")
    p, sw = portfolio(series, days)
    m = p.groupby(p.index.tz_localize(None).to_period("M")).agg({"filtered": "sum", "always": "sum", "tbill": "sum"})
    diff = m.filtered - m.always
    t, pv = one_sided(diff)
    y = p.groupby(p.index.year).agg({"filtered": "sum", "always": "sum", "tbill": "sum", "open_share": "mean"})
    res = {"config_sha256": config_hash(), "run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "H1": {"months": int(len(diff)), "mean": float(diff.mean()), "t": t, "p": pv, "outcome": "supportata" if pv <= 0.05 else "non supportata",
                  "filtered_year": float(m.filtered.mean() * 12), "always_year": float(m.always.mean() * 12), "tbill_year": float(m.tbill.mean() * 12),
                  "filtered_worst_month": float(m.filtered.min()), "always_worst_month": float(m.always.min()),
                  "open_share": float(p.open_share.mean()), "switches": {k: int(v) for k, v in sw.items()},
                  "by_year": {str(k): {kk: float(vv) for kk, vv in r.items()} for k, r in y.iterrows()}}}
    RESULTS.write_text(json.dumps(res, indent=1, ensure_ascii=False))
    REPORT.write_text(report(res))
    return res


def fetch_hl(coin, start_ms):
    """Hourly funding from Hyperliquid's public API since start_ms; raw pages saved in data/v15/."""
    rows, s, i = [], start_ms, 0
    while True:
        body = json.dumps({"type": "fundingHistory", "coin": coin, "startTime": s}).encode()
        req = urllib.request.Request("https://api.hyperliquid.xyz/info", body, {"Content-Type": "application/json"})
        raw = urllib.request.urlopen(req, timeout=30).read()
        (data_dir() / f"hl_{coin}_{s}.json").write_bytes(raw)
        x = json.loads(raw)
        if not x:
            break
        rows += [(k["time"], float(k["fundingRate"])) for k in x]
        if len(x) < 100 or x[-1]["time"] + 1 <= s:
            break
        s = x[-1]["time"] + 1
        i += 1
        time.sleep(0.5)
    d = pd.DataFrame(rows, columns=["t", "funding"]).drop_duplicates("t")
    return pd.Series(d.funding.values, index=pd.to_datetime(d.t, unit="ms", utc=True).floor("h")).groupby(level=0).sum().sort_index()


def forward(now=None):
    now = now or pd.Timestamp.now(tz="UTC")
    last = now.normalize() - pd.Timedelta(days=1)
    if last < START_FWD:
        return None, None, 0
    start_ms = int((START_FWD - pd.Timedelta(days=8)).timestamp() * 1000)
    series = {c: fetch_hl(c, start_ms) for c in COINS}
    days = pd.date_range(START_FWD, last, freq="D", tz="UTC")
    p, sw = portfolio(series, days)
    return p, sw, len(days)


def stato():
    """Days counted and share of days open so far. Returns are not computed before the judgement date."""
    check_frozen()
    p, sw, n = forward()
    if p is None:
        print("la prova parte il 10 dicembre 2026: ancora nessun giorno")
        return
    print(f"giorni contati {n}, aperto il {100 * p.open_share.mean():.0f}% dei giorni, cambi {sw}; giudizio il {load_config()['H2']['judge_on']}")


def giudizio(confirm=False):
    cfg = load_config()
    check_frozen()
    if JUDGEMENT.exists():
        raise SystemExit("v15 H2 è già stato giudicato: si fa una volta sola")
    if pd.Timestamp.now(tz="UTC") < pd.Timestamp(cfg["H2"]["judge_on"], tz="UTC"):
        raise SystemExit(f"il giudizio è il {cfg['H2']['judge_on']}: prima non si guardano i rendimenti")
    if not confirm:
        raise SystemExit("aggiungi --confirm: il giudizio si fa una volta sola")
    p, sw, n = forward()
    wk = p.groupby((p.index - START_FWD).days // 7).agg({"filtered": "sum", "always": "sum", "tbill": "sum"})
    wk = wk.iloc[:-1] if n % 7 else wk
    diff = wk.filtered - wk.tbill
    t, pv = one_sided(diff)
    res = {"config_sha256": config_hash(), "run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "H2": {"weeks": int(len(diff)), "mean": float(diff.mean()), "t": t, "p": pv, "outcome": "supportata" if pv <= 0.05 else "non supportata",
                  "filtered_year": float(wk.filtered.mean() * 52), "always_year": float(wk.always.mean() * 52), "tbill_year": float(wk.tbill.mean() * 52),
                  "open_share": float(p.open_share.mean()), "switches": {k: int(v) for k, v in sw.items()}}}
    JUDGEMENT.write_text(json.dumps(res, indent=1, ensure_ascii=False))
    return res


def pct(x, d=2):
    return "–" if x is None or x != x else f"{100 * x:+.{d}f}%".replace(".", ",").replace("-", "−")


def num(x):
    return f"{x:+.2f}".replace(".", ",").replace("-", "−")


def report(res):
    A = res["H1"]
    L = ["# v15: il carry sul funding aperto solo quando paga, sulla storia", "",
         f"H1 eseguito una volta sola il {res['run_at'][:10]} con `python -m bzd.v15 storico --confirm`, sulla configurazione `config/setups_v15.json` (SHA-256 `{res['config_sha256']}`) fissata prima in `docs/PREREGISTRAZIONE_v15.md`.", "",
         "Regola: ogni giorno, per BTC ed ETH, carry aperto se il funding degli ultimi 7 giorni (all'anno, sul capitale) supera il T-bill; altrimenti fermi al tasso del T-bill. Ogni cambio costa lo 0,1% del nozionale. Funding di Binance.", "",
         f"**Filtrato meno sempre aperto: {pct(A['mean'], 3)} al mese su {A['months']} mesi, t {num(A['t'])}, p {A['p']:.3f}.** Esito: {A['outcome']}.".replace("p 0.", "p 0,"), "",
         "| | All'anno | Mese peggiore |", "|---|---:|---:|",
         f"| Carry filtrato | {pct(A['filtered_year'])} | {pct(A['filtered_worst_month'])} |",
         f"| Carry sempre aperto (v14) | {pct(A['always_year'])} | {pct(A['always_worst_month'])} |",
         f"| T-bill | {pct(A['tbill_year'])} | |", "",
         f"Aperto il {100 * A['open_share']:.0f}% dei giorni; cambi: " + ", ".join(f"{k} {v}" for k, v in A["switches"].items()) + ".", "",
         "| Anno | Filtrato | Sempre aperto | T-bill | Giorni aperti |", "|---|---:|---:|---:|---:|"]
    L += [f"| {y} | {pct(r['filtered'])} | {pct(r['always'])} | {pct(r['tbill'])} | {100 * r['open_share']:.0f}% |" for y, r in A["by_year"].items()]
    L += ["", "## H2, sui dati futuri di Hyperliquid", "",
          "Dal 10 dicembre 2026, un solo sguardo il 10 giugno 2027 (`python -m bzd.v15 giudizio --confirm`). Fino ad allora `python -m bzd.v15 stato` mostra solo i giorni contati e la quota di giorni aperti."]
    return "\n".join(L) + "\n"


def main(argv):
    cmd = argv[0] if argv else ""
    if cmd == "storico":
        print(json.dumps(storico("--confirm" in argv)["H1"], indent=1, ensure_ascii=False))
        return 0
    if cmd == "stato":
        stato()
        return 0
    if cmd == "giudizio":
        print(json.dumps(giudizio("--confirm" in argv)["H2"], indent=1, ensure_ascii=False))
        return 0
    if cmd == "resoconto":
        REPORT.write_text(report(json.loads(RESULTS.read_text())))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
