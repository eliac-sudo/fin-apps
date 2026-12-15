"""v26: chokepoint transit drops and grave news vs the shares of the shipping companies that carry those goods.

    python -m bzd.v26 storico --confirm     once: the historical part (transits), exploratory with frozen rules
    python -m bzd.v26 registra              every 6 hours (timer bzd-stretti): new transits and GSCPI, grave stories, forward events
    python -m bzd.v26 futuro                the forward test so far (for the looks of 30 Jun and 31 Dec 2027)

Rules in config/setups_v26.json, whose SHA-256 is written in the pre-registration docs/PREREGISTRAZIONE_v26.md.
"""
import hashlib
import json
import os
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "config" / "setups_v26.json"
DOC = ROOT / "docs" / "PREREGISTRAZIONE_v26.md"
RESULTS = ROOT / "config" / "validation_v26_storico.json"
REPORT = ROOT / "docs" / "V26_STORICO.md"
CFG = json.loads(CONFIG.read_text())
BASKETS = {k: v for k, v in CFG["baskets"].items() if isinstance(v, list)}
BENCH = CFG["baskets"]["benchmark"]
CHOKE = CFG["chokepoints"]
NEWS_PLACES = CFG["forward"]["news"]["places"]
FIRST, LAST = "2019-04-08", "2026-11-01"
FROZEN = "2026-12-15"
DROP, MIN_BASE, COOLDOWN, LAG, HOLD = .80, 10, 120, 7, 28
NEWS_MIN, NEWS_COOLDOWN, NEWS_HOLD = 3, 7, 7
SEED, DRAWS, MIN_EVENTS, MIN_FORWARD = 26, 10_000, 6, 10


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def check_frozen():
    if sha(CONFIG) not in DOC.read_text():
        raise SystemExit("lo SHA della configurazione non è nella pre-registrazione: niente test")


def data_dir(root=None):
    from .recorder import BASE
    return Path(root or os.environ.get("BZD_DATA", BASE / "data")) / "v26"


# ---- transit events
def events(s, first=FIRST, last=LAST, drop=DROP):
    """Days t (ISO) where the 7-day mean of ships is at most `drop` times the mean of days t-97 .. t-8, that mean is at least
    10 ships a day, and no event at the same chokepoint in the 120 days before. `s` is one chokepoint of transiti.json."""
    n = pd.Series([np.nan if x is None else x for x in s["n_total"]], index=pd.to_datetime(s["dates"]), dtype=float)
    n = n.asfreq("D")  # a missing day stays missing, it does not shift the windows
    week = n.rolling(7, min_periods=7).mean()
    base = n.shift(8).rolling(90, min_periods=60).mean()
    hit = (week <= drop * base) & (base >= MIN_BASE)
    out, prev = [], None
    for t in hit[hit].index:
        if not (pd.Timestamp(first) <= t <= pd.Timestamp(last)):
            continue
        if prev is None or (t - prev).days > COOLDOWN:
            out.append(t.date().isoformat())
            prev = t
    return out


def eligible(s, first=FIRST, last=LAST):
    """Every day in the window whose 90-day base is at least 10 ships: the pool the random sets are drawn from."""
    n = pd.Series([np.nan if x is None else x for x in s["n_total"]], index=pd.to_datetime(s["dates"]), dtype=float).asfreq("D")
    base = n.shift(8).rolling(90, min_periods=60).mean()
    ok = base[(base >= MIN_BASE) & (base.index >= pd.Timestamp(first)) & (base.index <= pd.Timestamp(last))]
    return [t.date().isoformat() for t in ok.index]


# ---- prices and outcomes
def prices(symbols):
    from .v17 import yahoo_daily
    return {s: yahoo_daily(s) for s in symbols}


def ret(series, start, days):
    """Return from the first close on or after `start` to the first close on or after that close's date + `days`."""
    if series is None or not len(series):
        return None
    idx = series.index
    i = idx.searchsorted(pd.Timestamp(start))
    if i >= len(idx):
        return None
    j = idx.searchsorted(idx[i] + pd.Timedelta(days=days))
    if j >= len(idx):
        return None
    return float(series.iloc[j] / series.iloc[i] - 1)


def outcome(px, basket, start, days):
    """Equal-weight basket return minus the benchmark's, between the same rules' dates; None when nothing or no benchmark."""
    rs = [r for r in (ret(px.get(s), start, days) for s in BASKETS[basket]) if r is not None]
    b = ret(px.get(BENCH), start, days)
    if not rs or b is None:
        return None
    return float(np.mean(rs) - b)


def one_sided(x):
    x = np.asarray(x, float)
    if len(x) < 2 or np.std(x) == 0:
        return None, None
    t = stats.ttest_1samp(x, 0).statistic
    return float(t), float(stats.t.sf(t, len(x) - 1))


def placebo(ev, pools, seed=SEED, draws=DRAWS):
    """Share of random sets (one random eligible day of the same chokepoint per event) whose mean is at least the events' mean."""
    rng = np.random.default_rng(seed)
    mean = np.mean([o for _, o in ev])
    arrays = [np.asarray(pools[cp], float) for cp, _ in ev]
    sims = np.zeros(draws)
    for a in arrays:
        sims += a[rng.integers(0, len(a), draws)]
    sims /= len(arrays)
    return float((np.sum(sims >= mean) + 1) / (draws + 1)), float(np.mean(sims))


def judge(tr, px, drop=DROP, days=HOLD, with_placebo=True):
    rows, pools = [], {}
    for cp, basket in CHOKE.items():
        s = tr.get(cp)
        if not s:
            continue
        for t in events(s, drop=drop):
            start = (date.fromisoformat(t) + timedelta(days=LAG)).isoformat()
            o = outcome(px, basket, start, days)
            row = {"chokepoint": cp, "t": t, "entry_from": start, "basket": basket, "outcome": o,
                   "all": {b: outcome(px, b, start, days) for b in BASKETS}, "brent": ret(px.get("BZ=F"), start, days)}
            rows.append(row)
        if with_placebo:
            pool = [outcome(px, basket, (date.fromisoformat(t) + timedelta(days=LAG)).isoformat(), days) for t in eligible(s)]
            pools[cp] = [o for o in pool if o is not None]
    good = [(r["chokepoint"], r["outcome"]) for r in rows if r["outcome"] is not None]
    t, p = one_sided([o for _, o in good])
    res = {"events": rows, "n": len(good), "mean": float(np.mean([o for _, o in good])) if good else None, "t": t, "p": p,
           "hit_rate": float(np.mean([o > 0 for _, o in good])) if good else None}
    if with_placebo and good:
        res["placebo_p"], res["placebo_mean"] = placebo(good, pools)
    return res


def storico(confirm=False):
    from . import stretti
    check_frozen()
    if RESULTS.exists():
        raise SystemExit("la parte storica di v26 è già stata fatta: config/validation_v26_storico.json")
    if not confirm:
        raise SystemExit("aggiungi --confirm: gira una volta sola")
    tr = stretti.load("transiti.json")
    if not tr:
        raise SystemExit("mancano i transiti: python -m bzd.stretti aggiorna")
    px = prices(sorted({s for b in BASKETS.values() for s in b} | {BENCH, "BZ=F"}))
    main = judge(tr, px)
    judgeable = main["n"] >= MIN_EVENTS
    verdict = {"judgeable": judgeable, "H1": bool(judgeable and main["p"] is not None and main["p"] < .05),
               "H2": bool(judgeable and main.get("placebo_p") is not None and main["placebo_p"] < .05)}
    verdict["holds"] = verdict["H1"] and verdict["H2"]
    desc = {"h5": judge(tr, px, days=7, with_placebo=False), "h60": judge(tr, px, days=84, with_placebo=False),
            "drop70": judge(tr, px, drop=.70, with_placebo=False), "drop90": judge(tr, px, drop=.90, with_placebo=False)}
    by_cp = {}
    for r in main["events"]:
        if r["outcome"] is not None:
            by_cp.setdefault(r["chokepoint"], []).append(r["outcome"])
    rec = {"version": "v26", "run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "config_sha256": sha(CONFIG), "window": [FIRST, LAST],
           "transits_last_day": max(s["dates"][-1] for s in tr.values()), "main": main, "verdict": verdict,
           "descriptive": {k: {kk: v[kk] for kk in ("n", "mean", "t", "p", "hit_rate")} for k, v in desc.items()},
           "by_chokepoint": {k: {"n": len(v), "mean": float(np.mean(v))} for k, v in by_cp.items()}}
    RESULTS.write_text(json.dumps(rec, indent=1, default=float))
    REPORT.write_text(report(rec))
    print(json.dumps({"verdict": verdict, **{k: main[k] for k in ("n", "mean", "t", "p", "hit_rate", "placebo_p", "placebo_mean") if k in main},
                      "descriptive": rec["descriptive"], "by_chokepoint": rec["by_chokepoint"]}, indent=1, default=float))
    return rec


def report(rec):
    m, v = rec["main"], rec["verdict"]
    pct = lambda x: "—" if x is None else f"{100 * x:+.1f}%".replace(".", ",")
    num = lambda x, d=3: "—" if x is None else f"{x:.{d}f}".replace(".", ",")
    lines = ["# v26 storico: stretti in crisi e azioni degli armatori", "",
             f"Fatto il {rec['run_at'][:10]}, configurazione SHA-256 `{rec['config_sha256']}`. Eventi dal {rec['window'][0]} al {rec['window'][1]}, transiti fino al {rec['transits_last_day']}. "
             "Esplorativo a regole fisse: i grandi episodi erano noti (vedi la pre-registrazione).", "",
             "## Verdetto", "",
             f"- Eventi: {m['n']}" + ("" if v["judgeable"] else f" (meno di {MIN_EVENTS}: non giudicabile)"),
             f"- Risultato medio a 28 giorni contro SPY: {pct(m['mean'])}, positivo nel {pct(m['hit_rate']).lstrip('+')} degli eventi",
             f"- H1 (media > 0): t {num(m['t'], 2)}, p {num(m['p'])} → {'regge' if v['H1'] else 'non regge'}",
             f"- H2 (sopra il caso): media dei gruppi casuali {pct(m.get('placebo_mean'))}, p {num(m.get('placebo_p'))} → {'regge' if v['H2'] else 'non regge'}",
             f"- **La teoria {'regge' if v['holds'] else 'non regge'} sullo storico.**", "",
             "## Solo descrittivi", "", "| Variante | Eventi | Media contro SPY | Positivi | p |", "|---|---|---|---|---|"]
    names = {"h5": "Orizzonte 5 giorni", "h60": "Orizzonte 60 giorni", "drop70": "Soglia 0,70", "drop90": "Soglia 0,90"}
    for k, d in rec["descriptive"].items():
        lines.append(f"| {names[k]} | {d['n']} | {pct(d['mean'])} | {pct(d['hit_rate']).lstrip('+')} | {num(d['p'])} |")
    lines += ["", "## Gli eventi", "", "| Stretto | Giorno | Paniere | Contro SPY | Petroliere | Container | Rinfuse | Brent |", "|---|---|---|---|---|---|---|---|"]
    for r in m["events"]:
        a = r["all"]
        lines.append(f"| {r['chokepoint']} | {r['t']} | {r['basket']} | {pct(r['outcome'])} | {pct(a['petroliere'])} | {pct(a['container'])} | {pct(a['rinfuse'])} | {pct(r['brent'])} |")
    return "\n".join(lines) + "\n"


# ---- forward
def _key(title):
    return re.sub(r"[^a-z0-9]", "", title.lower())[:70]


def registra(root=None, now=None, news_items=None, transits=None, px=None):
    """Save new grave headlines (first time seen) and find forward events. The first run only marks what is already there."""
    from . import mappa as M, stretti
    now = now or datetime.now(timezone.utc)
    d = data_dir(root)
    d.mkdir(parents=True, exist_ok=True)
    state_f = d / "stato.json"
    state = json.loads(state_f.read_text()) if state_f.exists() else {"start": None, "seen": {}, "news_events": [], "transit_events": []}
    first_run = state["start"] is None
    items = news_items if news_items is not None else M.headlines(root)[0]
    for it in items:
        if it["level"] != 3:
            continue
        k = _key(it["title"])
        if k not in state["seen"]:
            state["seen"][k] = {"seen": now.isoformat(timespec="minutes"), "time": it["time"], "title": it["title"], "places": it["places"], "init": first_run}
    if first_run:
        state["start"] = now.isoformat(timespec="minutes")
    # news events: >= 3 new grave stories at a place in 24 hours, 7 days apart
    since = now - timedelta(hours=24)
    fresh = [dict(time=v["seen"], title=v["title"], places=v["places"], level=3, goods=[], pub="", theme="attacchi")
             for v in state["seen"].values() if not v["init"] and datetime.fromisoformat(v["seen"]) >= since]
    fresh.sort(key=lambda x: x["time"], reverse=True)
    stories = M.group(fresh) if fresh else []
    for place in NEWS_PLACES:
        n = sum(1 for st in stories if place in st["places"])
        last = max((e["at"] for e in state["news_events"] if e["place"] == place), default=None)
        if n >= NEWS_MIN and (last is None or now - datetime.fromisoformat(last) >= timedelta(days=NEWS_COOLDOWN)):
            state["news_events"].append({"place": place, "at": now.isoformat(timespec="minutes"), "stories": n, "basket": NEWS_PLACES[place],
                                         "titles": [st["title"] for st in stories if place in st["places"]][:5]})
    # transit events after the freeze
    tr = transits if transits is not None else stretti.load("transiti.json", root)
    for cp in CHOKE:
        if tr and tr.get(cp):
            for t in events(tr[cp], first=(date.fromisoformat(FROZEN) + timedelta(days=1)).isoformat(), last="2100-01-01"):
                if not any(e["chokepoint"] == cp and e["t"] == t for e in state["transit_events"]):
                    state["transit_events"].append({"chokepoint": cp, "t": t, "basket": CHOKE[cp], "found": now.isoformat(timespec="minutes")})
    # keep the seen list small: a headline older than 10 days will not come back in a 4-day window
    cut = (now - timedelta(days=10)).isoformat()
    state["seen"] = {k: v for k, v in state["seen"].items() if v["seen"] >= cut}
    tmp = state_f.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False))
    tmp.replace(state_f)
    return {"start": state["start"], "first_run": first_run, "new_grave": sum(1 for v in state["seen"].values() if v["seen"] == now.isoformat(timespec="minutes")),
            "news_events": len(state["news_events"]), "transit_events": len(state["transit_events"])}


def futuro(root=None, px=None):
    state_f = data_dir(root) / "stato.json"
    if not state_f.exists():
        return {"start": None}
    state = json.loads(state_f.read_text())
    px = px or prices(sorted({s for b in BASKETS.values() for s in b} | {BENCH}))
    part = lambda rows: (lambda xs: {"events": len(rows), "with_outcome": len(xs), "mean": float(np.mean(xs)) if xs else None,
                                     "p": one_sided(xs)[1] if len(xs) >= 2 else None,
                                     "holds": bool(len(xs) >= MIN_FORWARD and np.mean(xs) > 0 and (one_sided(xs)[1] or 1) < .05)})([r for r in rows if r is not None])
    news = [outcome(px, e["basket"], (datetime.fromisoformat(e["at"]).date() + timedelta(days=1)).isoformat(), NEWS_HOLD) for e in state["news_events"]]
    trans = [outcome(px, e["basket"], (date.fromisoformat(e["t"]) + timedelta(days=LAG)).isoformat(), HOLD) for e in state["transit_events"]]
    return {"start": state["start"], "news": part(news), "transits": part(trans)}


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "storico":
        storico("--confirm" in sys.argv)
    elif cmd == "registra":
        from . import stretti
        print(datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"), "stretti", json.dumps(stretti.aggiorna(), default=str), flush=True)
        check_frozen()
        print(datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"), "v26", json.dumps(registra()), flush=True)
    elif cmd == "futuro":
        print(json.dumps(futuro(), indent=1, default=float))
    else:
        print(__doc__)
