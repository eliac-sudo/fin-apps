"""Pre-registration v22 (docs/PREREGISTRAZIONE_v22.md): the v19 rule on Binance USDT-M futures. Shorting newly listed
perpetuals for 30 days, hedged with BTC.

    python -m bzd.v22 storico --confirm     once
    python -m bzd.v22 stato                 forward test: number of new listings only
    python -m bzd.v22 giudizio --confirm    forward test, at each look of config/setups_v22_futuro.json

Rules in config/setups_v22.json, whose SHA-256 is written in the pre-registration. Downloads from data.binance.vision cached in data/v22.
"""
import csv, hashlib, io, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request, zipfile
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from .recorder import BASE
from .v17 import holm, one_sided

CONFIG = BASE / "config" / "setups_v22.json"
DOC = BASE / "docs" / "PREREGISTRAZIONE_v22.md"
RESULTS = BASE / "config" / "validation_v22_storico.json"
REPORT = BASE / "docs" / "V22_STORICO.md"
S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
FILES = "https://data.binance.vision/"
HOLD, COST = 30, 0.002
WINDOWS = {"H1": ("2021-01-01", "2026-10-31"), "H2": ("2024-01-01", "2026-10-31")}
EXCLUDE = {"BTCUSDT", "DEFIUSDT", "BTCDOMUSDT", "FOOTBALLUSDT", "BLUEBIRDUSDT", "ALLUSDT"}
STABLE = {"USDC", "TUSD", "BUSD", "FDUSD", "USDP", "USDE", "USD1", "RLUSD"}


def load_config():
    return json.loads(CONFIG.read_text())


def config_hash():
    return hashlib.sha256(CONFIG.read_bytes()).hexdigest()


def check_frozen():
    if config_hash() not in DOC.read_text():
        raise SystemExit("lo SHA della configurazione non è nella pre-registrazione: niente test")


def data_dir():
    p = Path(os.environ.get("BZD_DATA", BASE / "data")) / "v22"
    p.mkdir(parents=True, exist_ok=True)
    return p


def fetch(url, cache, missing_ok=False):
    p = data_dir() / cache
    if p.exists():
        return p.read_bytes()
    for k in range(6):
        try:
            safe = urllib.parse.quote(url, safe=":/?&=%")  # some Binance symbols are in Chinese
            raw = urllib.request.urlopen(urllib.request.Request(safe, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()
            break
        except urllib.error.HTTPError as e:
            if e.code == 404 and missing_ok:
                raw = b""
                break
            if e.code not in (403, 429, 500, 502, 503) or k == 5:
                raise
            time.sleep(10 * (k + 1))
        except (urllib.error.URLError, TimeoutError):
            if k == 5:
                raise
            time.sleep(10 * (k + 1))
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(raw)
    time.sleep(0.1)
    return raw


def s3_list(prefix, cache, delimiter=True):
    """Every key (or common prefix, with delimiter) under prefix, following the pagination."""
    out, marker, page = [], "", 0
    while True:
        url = f"{S3}?prefix={prefix}" + ("&delimiter=/" if delimiter else "") + (f"&marker={marker}" if marker else "")
        x = fetch(url, f"{cache}_{page}.xml").decode()
        tag = "Prefix" if delimiter else "Key"
        found = re.findall(rf"<{tag}>([^<]+)</{tag}>", x.split("</Delimiter>", 1)[-1] if delimiter else x)
        out += [f for f in found if f != prefix]
        if "<IsTruncated>true</IsTruncated>" not in x:
            return out
        nxt = re.search(r"<NextMarker>([^<]+)</NextMarker>", x)
        marker = nxt.group(1) if nxt else out[-1]
        page += 1


def excluded_now():
    """Symbols Binance lists today as something other than a coin perpetual."""
    x = json.loads(fetch("https://fapi.binance.com/fapi/v1/exchangeInfo", "exchangeInfo.json"))["symbols"]
    return {s["symbol"] for s in x if s.get("contractType") != "PERPETUAL" or s.get("underlyingType") != "COIN"}


def universe():
    syms = [p.rstrip("/").rsplit("/", 1)[-1] for p in s3_list("data/futures/um/monthly/klines/", "list_klines")]
    bad = excluded_now() | EXCLUDE
    return sorted(s for s in syms if s.endswith("USDT") and "_" not in s and s not in bad and s[:-4] not in STABLE)


def months_of(sym, kind):
    """Archive months (YYYY-MM) available for a symbol: kind 'klines' (1d) or 'fundingRate'."""
    prefix = f"data/futures/um/monthly/klines/{sym}/1d/" if kind == "klines" else f"data/futures/um/monthly/fundingRate/{sym}/"
    keys = s3_list(prefix, f"list/{kind}_{sym}", delimiter=False)
    return sorted({m.group(1) for k in keys if k.endswith(".zip") for m in [re.search(r"(\d{4}-\d{2})\.zip$", k)] if m})


def ms(t):
    t = int(t)
    return t // 1000 if t > 10 ** 14 else t  # the archive moved some files to microseconds


def rows(sym, kind, month):
    if kind == "klines":
        path = f"data/futures/um/monthly/klines/{sym}/1d/{sym}-1d-{month}.zip"
    else:
        path = f"data/futures/um/monthly/fundingRate/{sym}/{sym}-fundingRate-{month}.zip"
    raw = fetch(FILES + path, f"files/{sym}/{kind}_{month}.zip", missing_ok=True)
    if not raw:
        return []
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        text = z.read(z.namelist()[0]).decode()
    return [r for r in csv.reader(io.StringIO(text)) if r and r[0][:1].isdigit()]


def opens(sym, months):
    r = [x for m in months for x in rows(sym, "klines", m)]
    s = pd.Series({pd.Timestamp(ms(x[0]), unit="ms", tz="UTC"): float(x[1]) for x in r}, dtype=float)
    return s.sort_index() if len(s) else pd.Series(dtype=float, index=pd.DatetimeIndex([], tz="UTC"))


def funding(sym, months):
    """Funding settlements: the archive's columns are calc_time, funding_interval_hours, last_funding_rate."""
    r = [x for m in months for x in rows(sym, "fundingRate", m)]
    s = pd.Series({pd.Timestamp(ms(x[0]), unit="ms", tz="UTC"): float(x[2]) for x in r}, dtype=float)
    return s.sort_index() if len(s) else pd.Series(dtype=float, index=pd.DatetimeIndex([], tz="UTC"))


def next_months(first, n=3):
    p = pd.Period(first, "M")
    return [str(p + k) for k in range(n)]


def event(sym, o, btc, f_coin, f_btc, first, last):
    """One listing: dict or None. o: daily opens of the coin; f_*: funding settlements."""
    listed = o.index[0]
    if not (first <= listed <= last):
        return None
    entry = listed + pd.Timedelta(days=2)
    after = o[o.index >= entry]
    if len(after) < 6 or after.index[0] != entry:
        return None
    exit_t = min(entry + pd.Timedelta(days=HOLD), after.index[-1])
    if entry not in btc.index or exit_t not in btc.index:
        return None
    r_coin, r_btc = after[exit_t] / after[entry] - 1, btc[exit_t] / btc[entry] - 1
    fc = float(f_coin[(f_coin.index > entry) & (f_coin.index <= exit_t)].sum())
    fb = float(f_btc[(f_btc.index > entry) & (f_btc.index <= exit_t)].sum())
    short = max(-r_coin, -1.0)
    total = max(short + r_btc + fc - fb - COST, -1.0)
    return {"coin": sym, "listed": str(listed.date()), "month": listed.strftime("%Y-%m"), "days": int((exit_t - entry).days),
            "coin_move": float(r_coin), "btc_move": float(r_btc), "funding": fc - fb, "unhedged": float(short + fc - COST / 2), "total": float(total)}


def summary(d, name):
    m = d.groupby("month").total.mean()
    t, p = one_sided(m) if len(m) > 2 else (float("nan"), 1.0)
    return {"name": name, "events": int(len(d)), "months": int(len(m)), "mean_month": float(m.mean()), "mean_event": float(d.total.mean()),
            "median_event": float(d.total.median()), "share_profit": float((d.total > 0).mean()), "share_months_up": float((m > 0).mean()),
            "t": t, "p": p, "informative": len(m) >= 12, "unhedged_mean": float(d.unhedged.mean()), "coin_move_median": float(d.coin_move.median()),
            "funding_mean": float(d.funding.mean()), "liquidations": int((d.total <= -0.999).sum()), "loss_over_half": float((d.total < -0.5).mean()),
            "mean_without_best10": float(d.nsmallest(max(len(d) - 10, 1), "total").total.mean()),
            "by_year": {str(y): {"events": int(len(g)), "mean": float(g.total.mean()), "share_profit": float((g.total > 0).mean())} for y, g in d.groupby(d.listed.str[:4])}}


def storico(confirm=False, log=print):
    cfg = load_config()
    check_frozen()
    if RESULTS.exists():
        raise SystemExit("v22 è già stato eseguito: si fa una volta sola")
    if not confirm:
        raise SystemExit("aggiungi --confirm: il test si fa una volta sola")
    syms = universe()
    log(f"{len(syms)} simboli", flush=True)
    btc_months = [m for m in months_of("BTCUSDT", "klines") if m >= "2020-12"]
    btc = opens("BTCUSDT", btc_months)
    f_btc = funding("BTCUSDT", [m for m in months_of("BTCUSDT", "fundingRate") if m >= "2020-12"])
    first_all, last_all = pd.Timestamp(WINDOWS["H1"][0], tz="UTC"), pd.Timestamp(WINDOWS["H1"][1], tz="UTC")
    ev, listings = [], []
    for k, s in enumerate(syms):
        km = months_of(s, "klines")
        if not km or not (WINDOWS["H1"][0][:7] <= km[0] <= WINDOWS["H1"][1][:7]):
            continue
        use = [m for m in next_months(km[0]) if m in km]
        o = opens(s, use)
        if o.empty:
            continue
        listings.append(str(o.index[0].date()))
        fm = set(months_of(s, "fundingRate"))
        e = event(s, o, btc, funding(s, [m for m in next_months(km[0]) if m in fm]), f_btc, first_all, last_all)
        if e:
            ev.append(e)
        if k % 50 == 0:
            log(f"{k}/{len(syms)}", flush=True)
    d = pd.DataFrame(ev)
    res = {"config_sha256": config_hash(), "run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "symbols": len(syms), "listings": len(listings)}
    for h, (a, b) in WINDOWS.items():
        res[h] = summary(d[(d.listed >= a) & (d.listed <= b)], cfg[h]["name"])
    keep = holm({h: res[h]["p"] for h in WINDOWS})
    for h in WINDOWS:
        res[h]["outcome"] = "non informativa" if not res[h]["informative"] else ("supportata" if keep[h] else "non supportata")
    res["best"] = d.nlargest(10, "total")[["coin", "listed", "total", "coin_move"]].to_dict("records")
    res["worst"] = d.nsmallest(10, "total")[["coin", "listed", "total", "coin_move"]].to_dict("records")
    lm = pd.Series(1, index=pd.to_datetime(listings)).sort_index()
    res["listings_2026_per_month"] = float(lm["2026-01":"2026-10"].count() / 10)
    RESULTS.write_text(json.dumps(res, indent=1, ensure_ascii=False))
    REPORT.write_text(report(res))
    return res


# ---- forward test (amendment in docs/PREREGISTRAZIONE_v22.md)

FWD_CONFIG = BASE / "config" / "setups_v22_futuro.json"
FWD_START = pd.Timestamp("2026-12-10", tz="UTC")
LOOKS = {"first": ("2027-07-10", "2027-05-31", 0.005), "final": ("2028-01-10", "2027-11-30", 0.048)}
MIN_WEEKS = 15


def fwd_results(look):
    return BASE / "config" / f"validation_v22_futuro_{look}.json"


def check_frozen_fwd():
    if hashlib.sha256(FWD_CONFIG.read_bytes()).hexdigest() not in DOC.read_text():
        raise SystemExit("lo SHA della prova sui dati futuri non è nella pre-registrazione: niente test")


def stato(now=None):
    """Only how many coin perpetuals Binance listed since the start; never prices."""
    now = now or pd.Timestamp.now(tz="UTC")
    if now < FWD_START:
        return {"inizio": str(FWD_START.date()), "listings": 0}
    raw = urllib.request.urlopen(urllib.request.Request("https://fapi.binance.com/fapi/v1/exchangeInfo", headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()
    x = json.loads(raw)["symbols"]
    start_ms = FWD_START.timestamp() * 1000
    n = sum(1 for a in x if a.get("contractType") == "PERPETUAL" and a.get("underlyingType") == "COIN" and a["symbol"].endswith("USDT")
            and a.get("onboardDate", 0) >= start_ms)
    looks = {k: v[0] for k, v in LOOKS.items() if not fwd_results(k).exists()}
    return {"inizio": str(FWD_START.date()), "listings": n, "sguardi": looks}


def week_summary(d):
    w = d.groupby(pd.to_datetime(d.listed).dt.strftime("%G-W%V")).total.mean()
    t, p = one_sided(w) if len(w) > 2 else (float("nan"), 1.0)
    return w, t, p


def giudizio(confirm=False, log=print):
    check_frozen_fwd()
    first_done = fwd_results("first").exists()
    if fwd_results("final").exists() or (first_done and json.loads(fwd_results("first").read_text())["outcome"] == "supportata"):
        raise SystemExit("la prova v22 è già stata giudicata")
    look = "final" if first_done else "first"
    on, until, alpha = LOOKS[look]
    now = pd.Timestamp.now(tz="UTC")
    if now < pd.Timestamp(on, tz="UTC"):
        raise SystemExit(f"lo sguardo «{look}» si fa dal {on}")
    if not confirm:
        raise SystemExit("aggiungi --confirm: ogni sguardo si fa una volta sola")
    for f in data_dir().glob("list*"):  # the symbol lists must be read fresh at each look
        if f.is_dir():
            for g in f.glob("*"):
                g.unlink()
        else:
            f.unlink()
    (data_dir() / "exchangeInfo.json").unlink(missing_ok=True)
    first, last = FWD_START, pd.Timestamp(until, tz="UTC")
    syms = universe()
    btc = opens("BTCUSDT", [m for m in months_of("BTCUSDT", "klines") if m >= "2026-11"])
    f_btc = funding("BTCUSDT", [m for m in months_of("BTCUSDT", "fundingRate") if m >= "2026-11"])
    ev = []
    for s in syms:
        km = months_of(s, "klines")
        if not km or not (first.strftime("%Y-%m") <= km[0] <= last.strftime("%Y-%m")):
            continue
        o = opens(s, [m for m in next_months(km[0]) if m in km])
        if o.empty:
            continue
        fm = set(months_of(s, "fundingRate"))
        e = event(s, o, btc, funding(s, [m for m in next_months(km[0]) if m in fm]), f_btc, first, last)
        if e:
            ev.append(e)
    d = pd.DataFrame(ev)
    w, t, p = week_summary(d) if len(d) else (pd.Series(dtype=float), float("nan"), 1.0)
    informative = len(w) >= MIN_WEEKS
    outcome = "non informativa" if not informative else ("supportata" if p <= alpha else ("non supportata" if look == "final" else "non ancora: si aspetta lo sguardo finale"))
    res = {"config_sha256": hashlib.sha256(FWD_CONFIG.read_bytes()).hexdigest(), "run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "look": look, "alpha": alpha, "listings_until": until, "events": int(len(d)), "weeks": int(len(w)),
           "mean_week": float(w.mean()) if len(w) else None, "t": t, "p": p, "outcome": outcome}
    if len(d):
        res.update({"mean_event": float(d.total.mean()), "median_event": float(d.total.median()), "share_profit": float((d.total > 0).mean()),
                    "liquidations": int((d.total <= -0.999).sum()), "mean_without_best10": float(d.nsmallest(max(len(d) - 10, 1), "total").total.mean())})
    fwd_results(look).write_text(json.dumps(res, indent=1, ensure_ascii=False))
    return res


def pct(x, d=1):
    return "–" if x is None or x != x else f"{100 * x:+.{d}f}%".replace(".", ",").replace("-", "−")


def report(r):
    L = ["# v22: short sulle monete appena quotate sui futures di Binance", "",
         f"Eseguito una volta sola il {r['run_at'][:10]} con `python -m bzd.v22 storico --confirm`, sulla configurazione `config/setups_v22.json` (SHA-256 `{r['config_sha256']}`) fissata prima in `docs/PREREGISTRAZIONE_v22.md`. Holm su due ipotesi, alpha 0,05.", "",
         "Regola (la stessa di v19): due giorni dopo la quotazione short sulla moneta nuova e long su BTCUSDT con lo stesso importo, per 30 giorni; funding incassato e pagato, costi 0,2%.", "",
         "| | Quotazioni | Mesi | Media a operazione | Mediana | In utile | Media dei mesi | t | p | Esito |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
    for h in WINDOWS:
        x = r[h]
        L.append(f"| {h} {x['name']} | {x['events']} | {x['months']} | {pct(x['mean_event'])} | {pct(x['median_event'])} | {100 * x['share_profit']:.0f}% | {pct(x['mean_month'])} | {x['t']:+.2f} | {x['p']:.3f} | {x['outcome']} |".replace(".", ",").replace("−", "−"))
    A = r["H1"]
    L += ["", f"Dal 2021: senza copertura (solo short) {pct(A['unhedged_mean'])}; movimento tipico della moneta nei 30 giorni {pct(A['coin_move_median'])}; funding netto {pct(A['funding_mean'], 2)}. "
          f"Liquidate {A['liquidations']}, perdite oltre metà {100 * A['loss_over_half']:.0f}%. Senza le 10 migliori {pct(A['mean_without_best10'])}. Mesi in utile {100 * A['share_months_up']:.0f}%. "
          "Quotazioni nel 2026: " + f"{r['listings_2026_per_month']:.1f}".replace(".", ",") + " al mese.", "",
          "| Anno | Quotazioni | Media | In utile |", "|---|---:|---:|---:|"]
    L += [f"| {y} | {v['events']} | {pct(v['mean'])} | {100 * v['share_profit']:.0f}% |" for y, v in A["by_year"].items()]
    L += ["", "| Le 10 migliori | Quotata | Risultato | Moneta |", "|---|---|---:|---:|"]
    L += [f"| {e['coin']} | {e['listed']} | {pct(e['total'])} | {pct(e['coin_move'])} |" for e in r["best"]]
    L += ["", "| Le 10 peggiori | Quotata | Risultato | Moneta |", "|---|---|---:|---:|"]
    L += [f"| {e['coin']} | {e['listed']} | {pct(e['total'])} | {pct(e['coin_move'])} |" for e in r["worst"]]
    return "\n".join(L) + "\n"


def main(argv):
    cmd = argv[0] if argv else ""
    if cmd == "storico":
        r = storico("--confirm" in argv)
        print(json.dumps({k: ({kk: vv for kk, vv in v.items() if kk != "by_year"} if isinstance(v, dict) else v) for k, v in r.items() if k not in ("best", "worst")}, indent=1, ensure_ascii=False))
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
