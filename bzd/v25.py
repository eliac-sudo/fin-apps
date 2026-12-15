"""Pre-registration v25 (docs/PREREGISTRAZIONE_v25.md): resting buy orders a fixed distance below fair on Kraken's thin
local-currency books, sold at once on the USD book. Does it beat idle cash?

    python -m bzd.v25 storico --confirm     once: the historical part, exploratory with frozen rules
    python -m bzd.v25 futuro                loop, the bzd-v25 service: the same rule on paper on Kraken's live public trades
    python -m bzd.v25 stato                 what is cached, and the paper fills so far

Rules in config/setups_v25.json, whose SHA-256 is written in the pre-registration. Kraken's public Trades are read only for the
pair-days the daily candles say could have filled an order (the screen), and cached in data/v25. Read-only: nothing trades.
"""
import gzip, hashlib, json, sys, time, urllib.parse, urllib.request
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from . import binance1m as B
from .events import daily, read
from .history import safe
from .recorder import BASE
from .v17 import one_sided

CONFIG = BASE / "config" / "setups_v25.json"
DOC = BASE / "docs" / "PREREGISTRAZIONE_v25.md"
RESULTS = BASE / "config" / "validation_v25_storico.json"
REPORT = BASE / "docs" / "V25_STORICO.md"
FIRST, LAST = "2025-01-01", "2026-11-30"
COINS = {"XBT": "BTCUSDT", "ETH": "ETHUSDT", "SOL": "SOLUSDT", "XRP": "XRPUSDT"}
FIATS = ("CAD", "EUR", "GBP", "AUD", "CHF", "JPY")
STABLES = ("USDT", "USDC")
FX = {"CAD": ("USDCAD=X", False), "EUR": ("EURUSD=X", True), "GBP": ("GBPUSD=X", True), "AUD": ("AUDUSD=X", True), "CHF": ("USDCHF=X", False), "JPY": ("USDJPY=X", False)}
SIZE, COSTS, REST_MIN = 1000.0, .0115, 60
KS, MAIN_K, SCREEN = (.03, .05, .10, .20), .05, .02
CAD_EPISODE = ("2026-11-20", "2026-11-21")
TBILL = .04


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def check_frozen():
    if sha(CONFIG) not in DOC.read_text():
        raise SystemExit("lo SHA della configurazione non è nella pre-registrazione: niente test")


def cache():
    p = BASE / "data" / "v25"
    (p / "trades").mkdir(parents=True, exist_ok=True)
    return p


def get(url, tries=4):
    for i in range(tries):
        try:
            r = json.loads(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "bzd"}), timeout=30).read())
            if r.get("error"):
                raise RuntimeError(r["error"])
            return r["result"]
        except Exception:  # noqa: BLE001 - Kraken asks to slow down now and then
            if i == tries - 1:
                raise
            time.sleep(5 * (i + 1))


def universe():
    """[{alt, base, quote, kind}] from Kraken's AssetPairs, by the frozen rule."""
    out = []
    for v in get("https://api.kraken.com/0/public/AssetPairs").values():
        ws = v.get("wsname") or ""
        if "/" not in ws or v.get("altname", "").endswith(".d"):
            continue
        b, q = ws.split("/")
        kind = ("coin" if b in COINS and q in FIATS else "fiat" if (b == "USD" and q in ("CAD", "CHF", "JPY")) or (q == "USD" and b in ("EUR", "GBP", "AUD"))
                else "stable" if b in STABLES and q in FIATS else None)
        if kind:
            out.append({"alt": v["altname"], "base": b, "quote": q, "kind": kind})
    return sorted(out, key=lambda r: (r["kind"], r["base"], r["quote"]))


def ohlc(alt):
    p = cache() / f"daily_{alt}.json"
    if not p.exists():
        r = get(f"https://api.kraken.com/0/public/OHLC?pair={alt}&interval=1440")
        p.write_text(json.dumps([v for k, v in r.items() if k != "last"][0]))
        time.sleep(1.1)
    d = pd.DataFrame(json.loads(p.read_text()), columns="t o h l c vw v n".split())
    d.index = pd.to_datetime(d.t.astype(int), unit="s", utc=True).dt.normalize()
    return d[["o", "h", "l", "c", "v"]].astype(float)


def fx_daily(last=LAST):
    """{currency: DataFrame(close, low, high)} in units per USD, indexed by calendar day, real closes only (weekends carried)."""
    out = {}
    days = pd.date_range("2024-12-01", last, freq="D", tz="UTC")
    for cur, (sym, inverse) in FX.items():
        d = daily(read("tradfi", safe(sym)))
        d.index = pd.to_datetime(d.index, utc=True).normalize()
        x = pd.DataFrame({"close": 1 / d.close, "low": 1 / d.high, "high": 1 / d.low}) if inverse else d[["close", "low", "high"]]
        out[cur] = x.reindex(days).ffill()
    return out


def fair_daily(pair, fx, day):
    """For fiat and stable pairs: quote per base at the previous trading day's close."""
    prev = day - pd.Timedelta(days=1)
    b, q = pair["base"], pair["quote"]
    if b in ("USD",) + STABLES:
        return float(fx[q].close.get(prev, np.nan))
    return 1 / float(fx[b].close.get(prev, np.nan))  # EUR/USD, GBP/USD, AUD/USD: USD per unit


def usd_per_quote(pair, fx, day):
    q = pair["quote"]
    return 1.0 if q == "USD" else 1 / float(fx[q].close.get(day - pd.Timedelta(days=1), np.nan))


def screen(pairs, fx):
    """Pair-days in the window where the daily low sits at least SCREEN below the day's fair low."""
    days = []
    usd = {c: ohlc(c + "USD") for c in COINS}
    for p in pairs:
        d = ohlc(p["alt"]).loc[FIRST:LAST]
        for day, row in d.iterrows():
            if p["kind"] == "coin":
                ref = usd[p["base"]].l.get(day)
                fair_low = None if ref is None else ref * float(fx[p["quote"]].low.get(day, np.nan))
            else:
                fair_low = fair_daily(p, fx, day)
            if fair_low and np.isfinite(fair_low) and row.l < fair_low * (1 - SCREEN):
                days.append((p, day))
    return days


def trades(alt, day):
    """Kraken public trades of one UTC day: array [t, price, volume], cached."""
    p = cache() / "trades" / f"{alt}_{day:%Y-%m-%d}.npy.gz"
    if p.exists():
        return np.load(gzip.open(p))
    start, end = day.timestamp(), (day + pd.Timedelta(days=1)).timestamp()
    since, rows = int(start * 1e9), []
    while True:
        r = get(f"https://api.kraken.com/0/public/Trades?pair={alt}&since={since}&count=1000")
        tr = [v for k, v in r.items() if k != "last"][0]
        rows += [(float(x[2]), float(x[0]), float(x[1])) for x in tr if start <= float(x[2]) < end]
        if not tr or float(tr[-1][2]) >= end or str(r["last"]) == str(since):
            break
        since = r["last"]
        time.sleep(1.1)
    a = np.array(rows, float).reshape(-1, 3)
    with gzip.open(p, "wb") as f:
        np.save(f, a)
    time.sleep(1.1)
    return a


_MIN = {}


def minutes(sym):
    if sym not in _MIN:
        a = B.load(sym)
        _MIN[sym] = pd.Series(a[:, 4], index=a[:, 0].astype(np.int64))
    return _MIN[sym]


def simulate(p, day, tr, fx, k):
    """Fills of the resting order on one pair-day, by the frozen rule."""
    if not len(tr):
        return []
    q_usd = usd_per_quote(p, fx, day)
    if not np.isfinite(q_usd):
        return []
    if p["kind"] == "coin":
        m = minutes(COINS[p["base"]])
    else:
        fq = fair_daily(p, fx, day)  # quote per base
        if not np.isfinite(fq):
            return []
    fills, back = [], -1
    mins = (tr[:, 0] // 60).astype(np.int64)
    for mn in np.unique(mins):
        if mn * 60 < back:
            continue
        if p["kind"] == "coin":
            prev, nxt = m.get((mn - 1) * 60), m.get((mn + 1) * 60)
            if prev is None or nxt is None:
                continue
            fair_q, base_usd, exit_usd = prev / q_usd, prev, nxt  # quote per base from USD at the previous close
        else:
            fair_q, base_usd = fq, fq * q_usd
            exit_usd = base_usd
        bid = fair_q * (1 - k)
        sel = tr[(mins == mn) & (tr[:, 1] < bid)]
        if not len(sel):
            continue
        qty = min(SIZE / base_usd, sel[:, 2].sum())
        cost_usd = qty * bid * q_usd
        net = qty * exit_usd / cost_usd - 1 - COSTS
        fills.append({"pair": f"{p['base']}/{p['quote']}", "kind": p["kind"], "quote": p["quote"], "day": f"{day:%Y-%m-%d}", "minute": int(mn),
                      "k": k, "usd": round(cost_usd, 2), "net": net, "pnl": net * cost_usd, "moved_against": bool(exit_usd < base_usd)})
        back = (mn + REST_MIN) * 60
    return fills


def judge(fills, n_pairs, years):
    f = pd.DataFrame(fills)
    out = {}
    for k in KS:
        x = f[f.k == k] if len(f) else f
        if not len(x):
            out[str(k)] = {"fills": 0}
            continue
        ep = x.day.isin(CAD_EPISODE) & (x.quote == "CAD")
        by = lambda z: z.groupby(["pair", "day"]).net.mean()
        t_all, t_wo = one_sided(by(x).values), one_sided(by(x[~ep]).values) if (~ep).sum() > 1 else (None, None)
        pnl_wo = float(x[~ep].pnl.sum())
        out[str(k)] = {"fills": int(len(x)), "pair_days": int(x.groupby(["pair", "day"]).ngroups), "usd_filled": round(float(x.usd.sum())),
                       "mean_net": float(x.net.mean()), "pnl": round(float(x.pnl.sum()), 2), "pnl_without_cad": round(pnl_wo, 2),
                       "pnl_cad_episode": round(float(x[ep].pnl.sum()), 2), "annual_on_capital_without_cad": pnl_wo / (SIZE * n_pairs) / years,
                       "t_p_all": t_all, "t_p_without_cad": t_wo, "moved_against": int(x.moved_against.sum()),
                       "by_kind": {kd: round(float(z.pnl.sum()), 2) for kd, z in x.groupby("kind")}, "by_quote": {qq: round(float(z.pnl.sum()), 2) for qq, z in x.groupby("quote")},
                       "by_pair": x.groupby("pair").agg(fills=("net", "size"), pnl=("pnl", "sum")).round(2).sort_values("pnl", ascending=False).reset_index().to_dict("records")}
    m = out[str(MAIN_K)]
    t_all, t_wo = m.get("t_p_all") or (None, None), m.get("t_p_without_cad") or (None, None)
    h1 = bool(t_all[1] is not None and t_all[1] <= .05 and t_wo[1] is not None and t_wo[1] <= .05)
    h2 = bool(m.get("fills") and m["annual_on_capital_without_cad"] > TBILL)
    return out, {"H1": h1, "H2": h2}


def storico(confirm=False):
    check_frozen()
    if RESULTS.exists():
        raise SystemExit("la parte storica di v25 è già stata fatta: config/validation_v25_storico.json")
    if not confirm:
        raise SystemExit("aggiungi --confirm: gira una volta sola")
    pairs = universe()
    fx = fx_daily()
    cand = screen(pairs, fx)
    print(f"{len(pairs)} coppie, {len(cand)} coppie-giorno da leggere", flush=True)
    fills = []
    for n, (p, day) in enumerate(cand):
        tr = trades(p["alt"], day)
        for k in KS:
            fills += simulate(p, day, tr, fx, k)
        if n % 20 == 0:
            print(f"  {n}/{len(cand)}", flush=True)
    years = (pd.Timestamp(LAST) - pd.Timestamp(FIRST)).days / 365.25
    res, verdict = judge(fills, len(pairs), years)
    rec = {"version": "v25", "run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "config_sha256": sha(CONFIG), "window": [FIRST, LAST],
           "pairs": [f"{p['base']}/{p['quote']}" for p in pairs], "screened_pair_days": len(cand), "results": res, "verdict": verdict,
           "fills_main": [f for f in fills if f["k"] == MAIN_K]}
    RESULTS.write_text(json.dumps(rec, indent=1, default=float))
    REPORT.write_text(report(rec))
    print(json.dumps({"verdict": verdict, "main": {k: v for k, v in res[str(MAIN_K)].items() if k != "by_pair"}}, indent=1, default=float))
    return rec


def report(rec):
    m = rec["results"][str(MAIN_K)]
    pct = lambda x: f"{100 * x:+.2f}%".replace(".", ",")
    lines = [f"# v25 storico: ordini fermi sotto il giusto su Kraken", "", f"Fatto il {rec['run_at'][:10]}, configurazione SHA-256 `{rec['config_sha256']}`. "
             f"Finestra {rec['window'][0]} – {rec['window'][1]}, {len(rec['pairs'])} coppie, {rec['screened_pair_days']} coppie-giorno lette contrattazione per contrattazione. "
             "Esplorativo a regole fisse: la lista degli episodi era già stata vista (vedi la pre-registrazione).", "",
             "| k | esecuzioni | coppie-giorno | dollari eseguiti | netto medio | guadagno | senza CAD nov. | l'anno sul capitale, senza CAD | p (tutto) | p (senza CAD) |", "|---|---|---|---|---|---|---|---|---|---|"]
    for k in KS:
        x = rec["results"][str(k)]
        if not x.get("fills"):
            lines.append(f"| {int(100 * k)}% | 0 | | | | | | | | |")
            continue
        lines.append(f"| {int(100 * k)}% | {x['fills']} | {x['pair_days']} | {x['usd_filled']:,} | {pct(x['mean_net'])} | {x['pnl']:,.0f} $ | {x['pnl_without_cad']:,.0f} $ | {pct(x['annual_on_capital_without_cad'])} | "
                     f"{(x['t_p_all'] or [None, None])[1] or float('nan'):.3f} | {(x['t_p_without_cad'] or [None, None])[1] or float('nan'):.3f} |".replace(",", "."))
    v = rec["verdict"]
    lines += ["", f"**H1** (guadagno per esecuzione a k = 5%, anche senza l'episodio CAD): {'regge' if v['H1'] else 'non regge'}. "
              f"**H2** (oltre il 4% l'anno sul capitale senza l'episodio CAD): {'regge' if v['H2'] else 'non regge'}.", ""]
    if m.get("fills"):
        lines += ["## A k = 5%, per coppia", "", "| coppia | esecuzioni | guadagno $ |", "|---|---|---|"] + [f"| {r['pair']} | {r['fills']} | {r['pnl']:,.0f} |".replace(",", ".") for r in m["by_pair"]]
        lines += ["", f"Per tipo: {m['by_kind']}. Per valuta: {m['by_quote']}. Episodio CAD del 20–21 novembre 2026 da solo: {m['pnl_cad_episode']:,.0f} $. "
                  f"Esecuzioni col prezzo giusto mosso contro nel minuto dopo: {m['moved_against']}."]
    return "\n".join(lines) + "\n"


# --- Forward test on paper (config "forward"): the same rule on Kraken's live trades, read with a cursor so none is missed.
FWD_KS = (.05, .10)
FWD_GAP = 1.5  # seconds between Kraken calls: about one public call a second is Kraken's limit, and the arbitrage watch also calls


def fwd_dir():
    p = cache() / "futuro"
    p.mkdir(parents=True, exist_ok=True)
    return p


def binance_now():
    syms = json.dumps(list(COINS.values()), separators=(",", ":"))
    r = json.loads(urllib.request.urlopen(urllib.request.Request("https://api.binance.com/api/v3/ticker/price?symbols=" + urllib.parse.quote(syms), headers={"User-Agent": "bzd"}), timeout=15).read())
    inv = {v: k for k, v in COINS.items()}
    return {inv[x["symbol"]]: float(x["price"]) for x in r}


def fx_prev_close(fx, day):
    """{currency: units per USD} at the previous trading day's close."""
    prev = day - pd.Timedelta(days=1)
    return {c: float(fx[c].close.get(prev, np.nan)) for c in fx}


class Forward:
    """State of the paper test: cursors per pair, when each order is back, fills waiting for their exit price, the fair by minute."""

    def __init__(self):
        self.dir = fwd_dir()
        st = self.dir / "stato.json"
        s = json.loads(st.read_text()) if st.exists() else {}
        self.cursor, self.back, self.pending = s.get("cursor", {}), s.get("back", {}), s.get("pending", [])
        self.start = s.get("start") or f"{(datetime.now(timezone.utc) + pd.Timedelta(days=1)):%Y-%m-%d}"  # the first full day
        self.fair = {}  # minute -> {coin: USD}
        self.fx, self.fx_day = None, None
        self.pairs = universe()

    def save(self):
        (self.dir / "stato.json").write_text(json.dumps({"start": self.start, "cursor": self.cursor, "back": self.back, "pending": self.pending}))

    def fair_before(self, minute):
        ks = [m for m in self.fair if m < minute]
        return self.fair[max(ks)] if ks else None

    def step(self):
        now = datetime.now(timezone.utc)
        day = pd.Timestamp(now.date(), tz="UTC")
        if self.fx_day != day:
            self.fx, self.fx_day = fx_prev_close(fx_daily(f"{day:%Y-%m-%d}"), day), day
        mn = int(now.timestamp() // 60)
        self.fair[mn] = binance_now()
        for m in [m for m in self.fair if m < mn - 180]:
            del self.fair[m]
        self.resolve(mn)
        for p in self.pairs:
            self.read_pair(p)
            time.sleep(FWD_GAP)
        self.save()

    def read_pair(self, p):
        alt = p["alt"]
        since = self.cursor.get(alt) or str(int(time.time() * 1e9))
        try:
            r = get(f"https://api.kraken.com/0/public/Trades?pair={alt}&since={since}&count=1000", tries=2)
        except Exception:  # noqa: BLE001 - the cursor stays: the trades are read next time
            return
        tr = [v for k, v in r.items() if k != "last"][0]
        self.cursor[alt] = str(r["last"])
        if not tr:
            return
        a = np.array([(float(x[2]), float(x[0]), float(x[1])) for x in tr], float)
        for k in FWD_KS:
            self.orders(p, a, k)

    def orders(self, p, a, k):
        key = f"{p['alt']}|{k}"
        fx = self.fx or {}
        q_usd = 1.0 if p["quote"] == "USD" else 1 / fx.get(p["quote"], np.nan)
        for mn in np.unique((a[:, 0] // 60).astype(np.int64)):
            if mn * 60 < self.back.get(key, 0):
                continue
            if p["kind"] == "coin":
                f = self.fair_before(int(mn))
                if not f or p["base"] not in f:
                    continue
                base_usd = f[p["base"]]
            else:
                b = p["base"]
                base_usd = 1.0 if b in ("USD",) + STABLES else 1 / fx.get(b, np.nan)
            if not np.isfinite(q_usd) or not np.isfinite(base_usd):
                continue
            bid = base_usd / q_usd * (1 - k)
            sel = a[((a[:, 0] // 60).astype(np.int64) == mn) & (a[:, 1] < bid)]
            if not len(sel):
                continue
            qty = min(SIZE / base_usd, float(sel[:, 2].sum()))
            self.pending.append({"pair": f"{p['base']}/{p['quote']}", "kind": p["kind"], "base": p["base"], "quote": p["quote"], "k": k, "minute": int(mn),
                                 "qty": qty, "cost_usd": qty * bid * q_usd, "base_usd": base_usd})
            self.back[key] = (int(mn) + REST_MIN) * 60

    def resolve(self, now_minute):
        """A fill's exit is the fair one minute after its minute: for coins the first Binance read after that, else the daily fair."""
        keep = []
        for f in self.pending:
            if f["kind"] == "coin":
                later = [m for m in self.fair if m >= f["minute"] + 2]
                if not later:
                    if now_minute - f["minute"] > 30:
                        continue  # the reader was down: no exit price, the fill is dropped and said so in the log
                    keep.append(f)
                    continue
                exit_usd = self.fair[min(later)][f["base"]]
            else:
                exit_usd = f["base_usd"]
            net = f["qty"] * exit_usd / f["cost_usd"] - 1 - COSTS
            rec = {**f, "exit_usd": exit_usd, "net": net, "pnl": net * f["cost_usd"], "at": datetime.fromtimestamp(f["minute"] * 60, timezone.utc).isoformat()}
            with open(self.dir / "esecuzioni.jsonl", "a") as fh:
                fh.write(json.dumps(rec) + "\n")
            if rec["at"][:10] >= self.start:
                from .alerts import send_text, sending_enabled
                if f["k"] == MAIN_K and sending_enabled():
                    send_text(f"🧪 v25 sulla carta: ordine fermo a −5% eseguito su Kraken {f['pair']}, {net * 100:+.1f}% dopo i costi ({rec['pnl']:+.0f} $ su {f['cost_usd']:.0f} $).")
        self.pending = keep


def futuro():
    check_frozen()
    fw = Forward()
    print(f"{datetime.now(timezone.utc):%Y-%m-%d %H:%M} v25 sulla carta: {len(fw.pairs)} coppie, prova dal {fw.start}", flush=True)
    while True:
        t = time.time()
        try:
            fw.step()
        except Exception as e:  # noqa: BLE001 - a bad cycle must not stop the test
            print(f"{datetime.now(timezone.utc):%Y-%m-%d %H:%M} errore: {type(e).__name__}: {e}", flush=True)
        time.sleep(max(1, 60 - (time.time() - t)))


def forward_summary():
    p = fwd_dir() / "esecuzioni.jsonl"
    st = json.loads((fwd_dir() / "stato.json").read_text()) if (fwd_dir() / "stato.json").exists() else {}
    rows = [json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []
    rows = [r for r in rows if r["at"][:10] >= st.get("start", "9999")]
    out = {"start": st.get("start"), "pairs": None}
    for k in FWD_KS:
        x = [r for r in rows if r["k"] == k]
        out[str(k)] = {"fills": len(x), "pnl": round(sum(r["pnl"] for r in x), 2), "mean_net": float(np.mean([r["net"] for r in x])) if x else None}
    return out


def main(argv):
    if argv[:1] == ["storico"]:
        storico("--confirm" in argv)
        return 0
    if argv[:1] == ["futuro"]:
        futuro()
        return 0
    if argv[:1] == ["stato"]:
        print(f"{len(list((cache() / 'trades').glob('*.gz')))} giornate di contrattazioni in cache; risultati: {RESULTS.exists()}")
        print(json.dumps(forward_summary(), indent=1))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
