"""Pre-registration v24 (docs/PREREGISTRAZIONE_v24.md): the new-listing short followed day by day with the daily highs,
so a 1x short is liquidated when the coin rises enough; and whether a stop or a later entry makes it better.

    python -m bzd.v24 storico --confirm     once
    python -m bzd.v24 giudizio --confirm    forward test of the stop at +50%, at each look of config/setups_v24_futuro.json

Rules in config/setups_v24.json, whose SHA-256 is written in the pre-registration. Same events and caches as v22
(Binance, data/v22) and v23 (Bybit, data/v23).
"""
import hashlib, json, sys
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from . import v22, v23
from .recorder import BASE
from .v17 import holm, one_sided

CONFIG = BASE / "config" / "setups_v24.json"
DOC = BASE / "docs" / "PREREGISTRAZIONE_v24.md"
RESULTS = BASE / "config" / "validation_v24_storico.json"
REPORT = BASE / "docs" / "V24_STORICO.md"
HOLD, COST, SLIP = 30, 0.002, 0.005
LIQ, LIQ_HALF = 1.90, 2.90
DAY = pd.Timedelta(days=1)
FIRST, LAST = v23.FIRST, v23.LAST
VARIANTS = {"base": (2, None), "s25": (2, 1.25), "s50": (2, 1.50), "d5": (5, None)}
HYP = {"H2": "s25", "H3": "s50", "H4": "d5"}


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def check_frozen():
    if sha(CONFIG) not in DOC.read_text():
        raise SystemExit("lo SHA della configurazione non è nella pre-registrazione: niente test")


def window_sum(f, a, b):
    return float(f[(f.index > a) & (f.index <= b)].sum())


def sim(c, btc, fc, fb, entry, stop=None, liq=LIQ):
    """One short from `entry`: (return on capital, how it ended) or None.

    c: daily candles of the coin (columns open, high); btc: daily BTC opens; fc, fb: funding settlements.
    Each day before the planned exit, in order: a gap open over the liquidation level liquidates; a gap open over the stop
    closes at the open; a high over the stop closes at the stop (plus slippage); a high over the liquidation level liquidates."""
    after = c[c.index >= entry]
    if len(after) < 6 or after.index[0] != entry:
        return None
    exit_t = min(entry + pd.Timedelta(days=HOLD), after.index[-1])
    if entry not in btc.index or exit_t not in btc.index:
        return None
    p0 = after.open.iloc[0]
    for d, row in after[after.index < exit_t].iterrows():
        if row.open >= p0 * liq:
            return -1.0, "liquidata"
        if stop and (row.open >= p0 * stop or row.high >= p0 * stop):
            at_open = row.open >= p0 * stop
            r = (row.open if at_open else p0 * stop) / p0 - 1
            close = d + DAY
            later = btc[btc.index >= close]
            if later.empty:
                return None
            bt = later.index[0]
            total = -r + (btc[bt] / btc[entry] - 1) + window_sum(fc, entry, bt) - window_sum(fb, entry, bt) - COST - (0 if at_open else SLIP)
            return max(total, -1.0), "stop"
        if row.high >= p0 * liq:
            return -1.0, "liquidata"
    r = after.open[exit_t] / p0 - 1
    total = -r + (btc[exit_t] / btc[entry] - 1) + window_sum(fc, entry, exit_t) - window_sum(fb, entry, exit_t) - COST
    return max(total, -1.0), "scadenza"


def exit_only(c, btc, fc, fb, entry):
    """v22/v23's rule: entry and exit prices only, loss capped at -100%."""
    after = c[c.index >= entry]
    exit_t = min(entry + pd.Timedelta(days=HOLD), after.index[-1])
    r = after.open[exit_t] / after.open.iloc[0] - 1
    return max(max(-r, -1.0) + (btc[exit_t] / btc[entry] - 1) + window_sum(fc, entry, exit_t) - window_sum(fb, entry, exit_t) - COST, -1.0)


def one_event(sym, c, btc, fc, fb, first=FIRST, last=LAST):
    if c.empty:
        return None
    listed = c.index[0]
    if not (first <= listed <= last):
        return None
    base_entry = listed + 2 * DAY
    if sim(c, btc, fc, fb, base_entry) is None:
        return None
    row = {"coin": sym, "listed": str(listed.date()), "month": listed.strftime("%Y-%m"), "exit_only": exit_only(c, btc, fc, fb, base_entry)}
    for k, (day, stop) in VARIANTS.items():
        x = sim(c, btc, fc, fb, listed + day * DAY, stop)
        row[k], row[k + "_end"] = (x if x else (np.nan, None))
    h = sim(c, btc, fc, fb, base_entry, liq=LIQ_HALF)
    row["half"] = -1.0 if h[1] == "liquidata" else 0.5 * h[0]
    row["half_end"] = h[1]
    return row


def bybit_candles(sym):
    x = v23.api("/v5/market/kline", f"k/{sym}_first.json", category="linear", symbol=sym, interval="D", start=1577836800000, limit=60)
    if not x:
        return pd.DataFrame(columns=["open", "high"], index=pd.DatetimeIndex([], tz="UTC"), dtype=float)
    return pd.DataFrame({"open": [float(k[1]) for k in x], "high": [float(k[2]) for k in x]},
                        index=pd.DatetimeIndex([pd.Timestamp(int(k[0]), unit="ms", tz="UTC") for k in x])).sort_index()


def bybit(log=print, first=FIRST, last=LAST):
    syms = v23.universe()
    btc, fb = v23.btc_opens(first, last), v23.btc_funding(first, last)
    out = []
    for k, s in enumerate(syms):
        c = bybit_candles(s)
        if not c.empty and first <= c.index[0] <= last:
            e = one_event(s, c, btc, v23.funding(s, c.index[0], c.index[0] + pd.Timedelta(days=37)), fb, first, last)
            if e:
                out.append(e)
        if k % 100 == 0:
            log(f"Bybit {k}/{len(syms)}", flush=True)
    return pd.DataFrame(out)


def binance_candles(sym, months):
    r = [x for m in months for x in v22.rows(sym, "klines", m)]
    if not r:
        return pd.DataFrame(columns=["open", "high"], index=pd.DatetimeIndex([], tz="UTC"), dtype=float)
    d = pd.DataFrame({"open": [float(x[1]) for x in r], "high": [float(x[2]) for x in r]},
                     index=pd.DatetimeIndex([pd.Timestamp(v22.ms(x[0]), unit="ms", tz="UTC") for x in r]))
    return d[~d.index.duplicated()].sort_index()


def binance(log=print, first=FIRST, last=LAST):
    syms = v22.universe()
    m0 = str(pd.Period(first.strftime("%Y-%m"), "M") - 1)
    btc = v22.opens("BTCUSDT", [m for m in v22.months_of("BTCUSDT", "klines") if m >= m0])
    fb = v22.funding("BTCUSDT", [m for m in v22.months_of("BTCUSDT", "fundingRate") if m >= m0])
    out = []
    for k, s in enumerate(syms):
        km = v22.months_of(s, "klines")
        if km and first.strftime("%Y-%m") <= km[0] <= last.strftime("%Y-%m"):
            c = binance_candles(s, [m for m in v22.next_months(km[0]) if m in km])
            fm = set(v22.months_of(s, "fundingRate"))
            e = one_event(s, c, btc, v22.funding(s, [m for m in v22.next_months(km[0]) if m in fm]), fb, first, last)
            if e:
                out.append(e)
        if k % 100 == 0:
            log(f"Binance {k}/{len(syms)}", flush=True)
    return pd.DataFrame(out)


def monthly(x, month):
    m = x.groupby(month).mean().dropna()
    t, p = one_sided(m) if len(m) > 2 else (float("nan"), 1.0)
    return {"months": int(len(m)), "mean_month": float(m.mean()) if len(m) else None, "t": float(t), "p": float(p), "informative": len(m) >= 12}


def worst5(x):
    x = x.dropna().sort_values()
    return float(x.iloc[:max(1, int(np.ceil(0.05 * len(x))))].mean()) if len(x) else None


def exchange(d):
    res = {"events": int(len(d)), "H1": {**monthly(d.base, d.month), "mean_event": float(d.base.mean())}}
    for h, v in HYP.items():
        both = d[d[v].notna() & d.base.notna()]
        res[h] = {**monthly(both[v] - both.base, both.month), "events": int(len(both)), "mean_variant": float(both[v].mean()), "mean_base": float(both.base.mean())}
    keep = holm({h: res[h]["p"] for h in ("H1", "H2", "H3", "H4")})
    for h, ok in keep.items():
        res[h]["holds"] = bool(ok and res[h]["informative"])
    res["variants"] = {v: {"events": int(d[v].notna().sum()), "mean": float(d[v].mean()), "share_profit": float((d[v] > 0).sum() / d[v].notna().sum()),
                           "liquidations": int((d[v + "_end"] == "liquidata").sum()), "stops": int((d[v + "_end"] == "stop").sum()), "worst5": worst5(d[v])}
                       for v in ("base", "s25", "s50", "d5")}
    res["exit_only"] = {"mean": float(d.exit_only.mean()), "at_minus_100": int((d.exit_only <= -0.999).sum()), "worst5": worst5(d.exit_only)}
    res["half"] = {"mean": float(d.half.mean()), "liquidations": int((d.half_end == "liquidata").sum()), "worst5": worst5(d.half)}
    res["by_year"] = {str(y): {"events": int(len(g)), "exit_only": float(g.exit_only.mean()), "base": float(g.base.mean()), "s50": float(g.s50.mean())}
                      for y, g in d.groupby(d.listed.str[:4])}
    return res


def storico(confirm=False, log=print):
    check_frozen()
    if RESULTS.exists():
        raise SystemExit("v24 è già stato eseguito: si fa una volta sola")
    if not confirm:
        raise SystemExit("aggiungi --confirm: il test si fa una volta sola")
    cfg = json.loads(CONFIG.read_text())
    by, bn = bybit(log), binance(log)
    res = {"config_sha256": sha(CONFIG), "run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "bybit": exchange(by), "binance": exchange(bn)}
    for h in ("H1", "H2", "H3", "H4"):
        a, b = res["bybit"][h], res["binance"][h]
        res[h] = {"name": cfg[h]["name"], "outcome": "non informativa" if not (a["informative"] and b["informative"]) else
                  ("supportata" if a["holds"] and b["holds"] else "non supportata")}
    RESULTS.write_text(json.dumps(res, indent=1, ensure_ascii=False))
    REPORT.write_text(report(res))
    return res


# ---- forward test of the stop at +50% (amendment in docs/PREREGISTRAZIONE_v24.md)

FWD_CONFIG = BASE / "config" / "setups_v24_futuro.json"
FWD_START = v22.FWD_START


def fwd_results(look):
    return BASE / "config" / f"validation_v24_futuro_{look}.json"


def check_frozen_fwd():
    if sha(FWD_CONFIG) not in DOC.read_text():
        raise SystemExit("lo SHA della prova sui dati futuri non è nella pre-registrazione: niente test")


def fresh_binance_lists():
    """v22's symbol lists must be read fresh at each look."""
    for f in v22.data_dir().glob("list*"):
        if f.is_dir():
            for g in f.glob("*"):
                g.unlink()
        else:
            f.unlink()
    (v22.data_dir() / "exchangeInfo.json").unlink(missing_ok=True)


def fwd_week(d):
    w = d.groupby(pd.to_datetime(d.listed).dt.strftime("%G-W%V")).s50.mean().dropna()
    t, p = one_sided(w) if len(w) > 2 else (float("nan"), 1.0)
    return w, t, p


def fwd_describe(d):
    s = d[d.s50.notna()]
    return {"events": int(len(s)), "mean_s50": float(s.s50.mean()), "share_profit": float((s.s50 > 0).mean()), "stops": int((s.s50_end == "stop").sum()),
            "liquidations": int((s.s50_end == "liquidata").sum()), "s50_minus_base": float((s.s50 - s.base).mean()), "exit_only": float(s.exit_only.mean())} if len(s) else {"events": 0}


def giudizio(confirm=False, log=print):
    check_frozen_fwd()
    first_done = fwd_results("first").exists()
    if fwd_results("final").exists() or (first_done and json.loads(fwd_results("first").read_text())["outcome"] == "supportata"):
        raise SystemExit("la prova v24 è già stata giudicata")
    look = "final" if first_done else "first"
    on, until, alpha = v22.LOOKS[look]
    if pd.Timestamp.now(tz="UTC") < pd.Timestamp(on, tz="UTC"):
        raise SystemExit(f"lo sguardo «{look}» si fa dal {on}")
    if not confirm:
        raise SystemExit("aggiungi --confirm: ogni sguardo si fa una volta sola")
    last = pd.Timestamp(until, tz="UTC")
    v23.CACHE = f"futuro_v24_{look}"
    fresh_binance_lists()
    parts = [x.assign(exchange=ex) for ex, x in (("bybit", bybit(log, FWD_START, last)), ("binance", binance(log, FWD_START, last))) if len(x)]
    d = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=["listed", "s50", "base", "exit_only", "s50_end", "exchange"])
    w, t, p = fwd_week(d) if len(d) else (pd.Series(dtype=float), float("nan"), 1.0)
    outcome = "non informativa" if len(w) < v22.MIN_WEEKS else ("supportata" if p <= alpha else ("non supportata" if look == "final" else "non ancora: si aspetta lo sguardo finale"))
    res = {"config_sha256": sha(FWD_CONFIG), "run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "look": look, "alpha": alpha,
           "listings_until": until, "events": int(d.s50.notna().sum()) if len(d) else 0, "weeks": int(len(w)), "mean_week": float(w.mean()) if len(w) else None,
           "t": t, "p": p, "outcome": outcome, **({ex: fwd_describe(d[d.exchange == ex]) for ex in ("bybit", "binance")} if len(d) else {})}
    if len(d):
        res["mean_event"] = float(d.s50.mean())
    fwd_results(look).write_text(json.dumps(res, indent=1, ensure_ascii=False))
    return res


def pct(x, d=1):
    return "–" if x is None or x != x else f"{100 * x:+.{d}f}%".replace(".", ",").replace("-", "−")


def num(x, d=2):
    return "–" if x != x else f"{x:+.{d}f}".replace(".", ",").replace("-", "−")


def p3(x):
    return f"{x:.3f}".replace(".", ",")


NAMES = {"base": "Nessuno stop", "s25": "Stop a +25%", "s50": "Stop a +50%", "d5": "Ingresso al 5° giorno"}


def report(r):
    L = ["# v24: le code dello short sulle monete nuove", "",
         f"Eseguito una volta sola il {r['run_at'][:10]} con `python -m bzd.v24 storico --confirm`, sulla configurazione `config/setups_v24.json` (SHA-256 `{r['config_sha256']}`) fissata prima in `docs/PREREGISTRAZIONE_v24.md`.", "",
         "Gli eventi di v22 (Binance) e v23 (Bybit), 2021–2026, seguiti giorno per giorno con il massimo di ogni candela: short a leva 1 liquidato se la moneta arriva a +90% dall'ingresso. Holm su quattro ipotesi dentro ogni exchange; un'ipotesi regge solo se regge su tutti e due.", "",
         "## Come leggerlo",
         "- **Media a operazione:** guadagno medio di uno short con lo stesso importo di capitale, coperto con BTC, al netto di funding e costi.",
         "- **Peggiori 5%:** la media del 5% di operazioni andate peggio: misura quanto fanno male le code.",
         "- **Solo ingresso e uscita:** il conto di v22 e v23, che ignorava cosa succedeva in mezzo.", "",
         "| Ipotesi | Bybit: differenza | p | Binance: differenza | p | Esito |", "|---|---:|---:|---:|---:|---|"]
    for h in ("H1", "H2", "H3", "H4"):
        a, b = r["bybit"][h], r["binance"][h]
        L.append(f"| {h} {r[h]['name']} | {pct(a['mean_month'])} | {p3(a['p'])} | {pct(b['mean_month'])} | {p3(b['p'])} | {r[h]['outcome']} |")
    L += ["", "H1 è la media per mese con le liquidazioni vere; H2–H4 la differenza media per mese rispetto a nessuno stop, sugli stessi eventi."]
    for ex, title in (("bybit", "Bybit"), ("binance", "Binance")):
        x = r[ex]
        L += ["", f"## {title}: {x['events']} quotazioni", "", "| | Media a operazione | In utile | Liquidate | Stop scattati | Peggiori 5% |", "|---|---:|---:|---:|---:|---:|",
              f"| Solo ingresso e uscita (v22/v23) | {pct(x['exit_only']['mean'])} | | {x['exit_only']['at_minus_100']} a −100% | | {pct(x['exit_only']['worst5'])} |"]
        for v in ("base", "s25", "s50", "d5"):
            y = x["variants"][v]
            L.append(f"| {NAMES[v]} | {pct(y['mean'])} | {100 * y['share_profit']:.0f}% | {y['liquidations']} | {y['stops']} | {pct(y['worst5'])} |")
        L.append(f"| Nessuno stop, leva 0,5 | {pct(x['half']['mean'])} | | {x['half']['liquidations']} | | {pct(x['half']['worst5'])} |")
        L += ["", "| Anno | Quotazioni | Solo ingresso e uscita | Nessuno stop | Stop a +50% |", "|---|---:|---:|---:|---:|"]
        L += [f"| {y} | {v['events']} | {pct(v['exit_only'])} | {pct(v['base'])} | {pct(v['s50'])} |" for y, v in x["by_year"].items()]
    return "\n".join(L) + "\n"


def main(argv):
    cmd = argv[0] if argv else ""
    if cmd == "storico":
        r = storico("--confirm" in argv)
        print(json.dumps({k: r[k] for k in ("H1", "H2", "H3", "H4")}, indent=1, ensure_ascii=False))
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
