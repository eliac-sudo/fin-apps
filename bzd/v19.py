"""Pre-registration v19 (docs/PREREGISTRAZIONE_v19.md): shorting newly listed Hyperliquid perpetuals for 30 days, hedged with BTC.

    python -m bzd.v19 storico --confirm     once
    python -m bzd.v19 stato                 forward test: counts only, never returns
    python -m bzd.v19 giudizio --confirm    forward test, once, when config/setups_v19_futuro.json allows it

Rules in config/setups_v19.json, whose SHA-256 is written in the pre-registration. Downloads cached in data/v19.
"""
import hashlib, json, os, sys, time, urllib.error, urllib.request
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from .recorder import BASE
from .v17 import one_sided

CONFIG = BASE / "config" / "setups_v19.json"
DOC = BASE / "docs" / "PREREGISTRAZIONE_v19.md"
RESULTS = BASE / "config" / "validation_v19_storico.json"
REPORT = BASE / "docs" / "V19_STORICO.md"
INFO = "https://api.hyperliquid.xyz/info"
DAY_MS = 86_400_000
HOLD, COST = 30, 0.002
FIRST, LAST = pd.Timestamp("2024-01-01", tz="UTC"), pd.Timestamp("2026-10-31", tz="UTC")


def load_config():
    return json.loads(CONFIG.read_text())


def config_hash():
    return hashlib.sha256(CONFIG.read_bytes()).hexdigest()


def check_frozen():
    if config_hash() not in DOC.read_text():
        raise SystemExit("lo SHA della configurazione non è nella pre-registrazione: niente test")


def data_dir():
    p = Path(os.environ.get("BZD_DATA", BASE / "data")) / "v19"
    p.mkdir(parents=True, exist_ok=True)
    return p


def info(body, cache=None, tries=6):
    p = data_dir() / cache if cache else None
    if p and p.exists():
        return json.loads(p.read_text())
    req = urllib.request.Request(INFO, json.dumps(body).encode(), {"Content-Type": "application/json"})
    for k in range(tries):
        try:
            raw = urllib.request.urlopen(req, timeout=60).read()
            break
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as e:
            if k == tries - 1 or (isinstance(e, urllib.error.HTTPError) and e.code not in (429, 500, 502, 503)):
                raise
            time.sleep(10 * (k + 1))
    if p:
        p.write_bytes(raw)
    time.sleep(0.4)
    return json.loads(raw)


def daily(coin, cache=True):
    x = info({"type": "candleSnapshot", "req": {"coin": coin, "interval": "1d", "startTime": 0, "endTime": 4102444800000}}, f"d_{coin}.json" if cache else None)
    return pd.Series([float(c["o"]) for c in x], index=pd.to_datetime([c["t"] for c in x], unit="ms", utc=True))


def funding(coin, start, end):
    rows, s = [], int(start.timestamp() * 1000)
    e = int(end.timestamp() * 1000)
    while s < e:
        x = info({"type": "fundingHistory", "coin": coin, "startTime": s, "endTime": e}, f"f_{coin}_{s}_{e}.json")
        if not x:
            break
        rows += [(k["time"], float(k["fundingRate"])) for k in x]
        if len(x) < 500:
            break
        s = x[-1]["time"] + 1
    return sum(f for t, f in rows if int(start.timestamp() * 1000) < t <= e)


def event(coin, opens, btc, first=FIRST, last=LAST):
    """One listing: returns dict or None. opens: daily opens of the coin."""
    listed = opens.index[0]
    if not (first <= listed <= last):
        return None
    entry = listed + pd.Timedelta(days=2)
    after = opens[opens.index >= entry]
    if len(after) < 6 or after.index[0] != entry:
        return None
    exit_t = min(entry + pd.Timedelta(days=HOLD), after.index[-1])
    p0, p1 = after[entry], after[exit_t]
    if entry not in btc.index or exit_t not in btc.index:
        return None
    r_coin, r_btc = p1 / p0 - 1, btc[exit_t] / btc[entry] - 1
    f_coin, f_btc = funding(coin, entry, exit_t), funding("BTC", entry, exit_t)
    short = max(-r_coin, -1.0)
    total = max(short + r_btc + f_coin - f_btc - COST, -1.0)
    return {"coin": coin, "listed": str(listed.date()), "month": listed.strftime("%Y-%m"), "days": int((exit_t - entry).days),
            "coin_move": float(r_coin), "btc_move": float(r_btc), "funding": float(f_coin - f_btc), "unhedged": float(short + f_coin - COST / 2),
            "total": float(total)}


def storico(confirm=False, log=print):
    cfg = load_config()
    check_frozen()
    if RESULTS.exists():
        raise SystemExit("v19 è già stato eseguito: si fa una volta sola")
    if not confirm:
        raise SystemExit("aggiungi --confirm: il test si fa una volta sola")
    meta = info({"type": "meta"}, "meta.json")["universe"]
    btc = daily("BTC")
    ev = []
    for k, a in enumerate(meta):
        if a["name"] == "BTC":
            continue
        o = daily(a["name"])
        if o.empty:
            continue
        e = event(a["name"], o, btc)
        if e:
            e["delisted"] = bool(a.get("isDelisted"))
            ev.append(e)
        if k % 25 == 0:
            log(f"{k}/{len(meta)}", flush=True)
    d = pd.DataFrame(ev)
    m = d.groupby("month").total.mean()
    t, p = one_sided(m) if len(m) > 2 else (float("nan"), 1.0)
    informative = len(m) >= 12
    res = {"config_sha256": config_hash(), "run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "events": int(len(d)), "months": int(len(m)), "mean_month": float(m.mean()), "mean_event": float(d.total.mean()),
           "median_event": float(d.total.median()), "share_profit": float((d.total > 0).mean()), "t": t, "p": p,
           "outcome": "non informativa" if not informative else ("supportata" if p <= 0.05 else "non supportata"),
           "unhedged_mean": float(d.unhedged.mean()), "coin_move_median": float(d.coin_move.median()), "funding_mean": float(d.funding.mean()),
           "delisted": int(d.delisted.sum()),
           "by_year": {str(y): {"events": int(len(g)), "mean": float(g.total.mean()), "share_profit": float((g.total > 0).mean())} for y, g in d.groupby(d.listed.str[:4])},
           "best": d.nlargest(10, "total")[["coin", "listed", "total", "coin_move"]].to_dict("records"),
           "worst": d.nsmallest(10, "total")[["coin", "listed", "total", "coin_move"]].to_dict("records")}
    RESULTS.write_text(json.dumps(res, indent=1, ensure_ascii=False))
    REPORT.write_text(report(res))
    return res


# ---- forward test (amendment in docs/PREREGISTRAZIONE_v19.md)

FWD_CONFIG = BASE / "config" / "setups_v19_futuro.json"
FWD_RESULTS = BASE / "config" / "validation_v19_futuro.json"
FWD_START = pd.Timestamp("2026-12-10", tz="UTC")
FWD_EARLIEST, FWD_DEADLINE, FWD_MONTHS = pd.Timestamp("2027-06-10", tz="UTC"), pd.Timestamp("2028-12-10", tz="UTC"), 12


def check_frozen_fwd():
    if hashlib.sha256(FWD_CONFIG.read_bytes()).hexdigest() not in DOC.read_text():
        raise SystemExit("lo SHA della prova sui dati futuri non è nella pre-registrazione: niente test")


def recorded_names(raw=None):
    """Every main-market name in the recorder's metaAndAssetCtxs snapshots on or after the start (markets removed later still count)."""
    import gzip
    raw = raw or Path(os.environ.get("BZD_DATA", BASE / "data")) / "raw" / "hl_ctx_main"
    names = set()
    for d in sorted(raw.glob("*")) if raw.exists() else []:
        if d.name < FWD_START.strftime("%Y-%m-%d"):
            continue
        for f in sorted(d.glob("*.json.gz"))[::16]:  # one snapshot every 4 hours is enough to see a market
            try:
                names |= {a["name"] for a in json.loads(gzip.decompress(f.read_bytes()))[0]["universe"]}
            except (OSError, ValueError, KeyError, IndexError, TypeError):
                continue
    return names


def fwd_listings(now):
    """[(coin, opens)] of the markets first listed from the start on, read fresh from the API (counts and dates only are used before the judgement)."""
    names = {a["name"] for a in info({"type": "meta"})["universe"]} | recorded_names()
    out = []
    for n in sorted(names - {"BTC"}):
        o = daily(n, cache=False)
        if not o.empty and FWD_START <= o.index[0] <= now:
            out.append((n, o))
    return out


def fwd_counts(listings, now):
    """Listings, events whose 30 days are over, and listing months with at least one such event."""
    done = [(n, o) for n, o in listings if o.index[0] + pd.Timedelta(days=2 + HOLD) <= now]
    return {"listings": len(listings), "completed": len(done), "months": len({o.index[0].strftime("%Y-%m") for _, o in done})}


def stato(now=None):
    now = now or pd.Timestamp.now(tz="UTC")
    if now < FWD_START:
        return {"inizio": str(FWD_START.date()), "listings": 0, "completed": 0, "months": 0}
    c = fwd_counts(fwd_listings(now), now)
    return {**c, "need_months": FWD_MONTHS, "earliest": str(FWD_EARLIEST.date()), "deadline": str(FWD_DEADLINE.date())}


def giudizio(confirm=False):
    check_frozen_fwd()
    if FWD_RESULTS.exists():
        raise SystemExit("la prova v19 è già stata giudicata: si fa una volta sola")
    now = pd.Timestamp.now(tz="UTC")
    if now < FWD_EARLIEST:
        raise SystemExit(f"il giudizio si fa dal {FWD_EARLIEST.date()}")
    listings = fwd_listings(now)
    c = fwd_counts(listings, now)
    if c["months"] < FWD_MONTHS and now < FWD_DEADLINE:
        raise SystemExit(f"{c['months']} mesi con operazioni finite su {FWD_MONTHS}: ancora presto")
    if not confirm:
        raise SystemExit("aggiungi --confirm: il giudizio si fa una volta sola")
    btc = daily("BTC", cache=False)
    ev = []
    for n, o in listings:
        if o.index[0] + pd.Timedelta(days=2 + HOLD) <= now:
            e = event(n, o, btc, FWD_START, now)
            if e:
                ev.append(e)
    d = pd.DataFrame(ev)
    m = d.groupby("month").total.mean() if len(d) else pd.Series(dtype=float)
    t, p = one_sided(m) if len(m) > 2 else (float("nan"), 1.0)
    res = {"config_sha256": hashlib.sha256(FWD_CONFIG.read_bytes()).hexdigest(), "run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           **c, "events": int(len(d)), "mean_month": float(m.mean()) if len(m) else None, "t": t, "p": p,
           "outcome": "non informativa" if len(m) < FWD_MONTHS else ("supportata" if p <= 0.05 else "non supportata")}
    if len(d):
        res.update({"mean_event": float(d.total.mean()), "median_event": float(d.total.median()), "share_profit": float((d.total > 0).mean()),
                    "unhedged_mean": float(d.unhedged.mean()), "liquidations": int((d.total <= -0.999).sum())})
    FWD_RESULTS.write_text(json.dumps(res, indent=1, ensure_ascii=False))
    return res


def pct(x, d=1):
    return "–" if x is None or x != x else f"{100 * x:+.{d}f}%".replace(".", ",").replace("-", "−")


def report(r):
    L = ["# v19: short sui perpetui appena quotati su Hyperliquid", "",
         f"Eseguito una volta sola il {r['run_at'][:10]} con `python -m bzd.v19 storico --confirm`, sulla configurazione `config/setups_v19.json` (SHA-256 `{r['config_sha256']}`) fissata prima in `docs/PREREGISTRAZIONE_v19.md`.", "",
         "Regola: due giorni dopo la quotazione short sulla moneta nuova e long su BTC con lo stesso importo, per 30 giorni; funding incassato e pagato, costi 0,2%.", "",
         f"**{r['events']} quotazioni in {r['months']} mesi: in media {pct(r['mean_event'])} a operazione, mediana {pct(r['median_event'])}, in utile il {100 * r['share_profit']:.0f}%. "
         f"Media dei mesi {pct(r['mean_month'])}, t {r['t']:+.2f}, p {r['p']:.3f}: {r['outcome']}.**".replace(".", ",", 0), "",
         f"Senza la copertura con BTC (solo short) in media {pct(r['unhedged_mean'])}. Movimento tipico della moneta nei 30 giorni {pct(r['coin_move_median'])}; funding netto in media {pct(r['funding_mean'], 2)}. Quotazioni poi chiuse da Hyperliquid: {r['delisted']}.", "",
         "| Anno | Quotazioni | Media | In utile |", "|---|---:|---:|---:|"]
    L += [f"| {y} | {v['events']} | {pct(v['mean'])} | {100 * v['share_profit']:.0f}% |" for y, v in r["by_year"].items()]
    L += ["", "| Le 10 migliori | Quotata | Risultato | Moneta |", "|---|---|---:|---:|"]
    L += [f"| {e['coin']} | {e['listed']} | {pct(e['total'])} | {pct(e['coin_move'])} |" for e in r["best"]]
    L += ["", "| Le 10 peggiori | Quotata | Risultato | Moneta |", "|---|---|---:|---:|"]
    L += [f"| {e['coin']} | {e['listed']} | {pct(e['total'])} | {pct(e['coin_move'])} |" for e in r["worst"]]
    return "\n".join(L) + "\n"


def main(argv):
    cmd = argv[0] if argv else ""
    if cmd == "storico":
        r = storico("--confirm" in argv)
        print(json.dumps({k: v for k, v in r.items() if k not in ("best", "worst")}, indent=1, ensure_ascii=False))
        return 0
    if cmd == "stato":
        print(json.dumps(stato(), indent=1, ensure_ascii=False))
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
