"""Pre-registration v10 (docs/PREREGISTRAZIONE_v10.md): the strategies of the most watched YouTube trading-strategy videos.

    python -m bzd.v10 conta                free: how many bars each strategy will see. No results
    python -m bzd.v10 storico --confirm    the test, once: trades, costs, monthly t-test, Holm

The rules come from written secondary sources (we have no transcripts) and are fixed in config/setups_v10.json, whose SHA-256 is
written in the pre-registration before the first run. Intraday strategies run on Binance one-minute candles (bzd/binance1m.py):
BTC and ETH as themselves, PAXG for gold and EURUSDT for EUR/USD, both stand-ins. Rayner Teo's daily strategy runs on SPY.
Every trade is measured in R (risk = entry to stop), net of a round-trip cost; a bar touching both stop and target counts as a stop.
"""
import hashlib, json, sys
from datetime import datetime, timezone

import numpy as np
import pandas as pd
from scipy import stats

from . import binance1m as B
from . import events as E
from . import indicators as I
from .history import safe
from .recorder import BASE

CONFIG = BASE / "config" / "setups_v10.json"
DOC = BASE / "docs" / "PREREGISTRAZIONE_v10.md"
RESULTS = BASE / "config" / "validation_v10_storico.json"
REPORT = BASE / "docs" / "V10_STORICO.md"
TF_MIN = {"1m": 1, "5m": 5, "15m": 15, "1h": 60}


def load_config():
    return json.loads(CONFIG.read_text())


def config_hash():
    return hashlib.sha256(CONFIG.read_bytes()).hexdigest()


# ---- data

_MIN = {}


def minutes(symbol, cfg):
    if symbol not in _MIN:
        a = B.load(symbol)
        lo, hi = (pd.Timestamp(x, tz="UTC").timestamp() for x in cfg["period_intraday"])
        _MIN[symbol] = a[(a[:, 0] >= lo) & (a[:, 0] < hi)]
    return _MIN[symbol]


def bars(symbol, tf, cfg):
    """OHLC at the timeframe, from the minutes. Columns t (bar start, seconds UTC), o, h, l, c."""
    a = minutes(symbol, cfg)
    if tf == "1m":
        return pd.DataFrame(a[:, :5], columns=["t", "o", "h", "l", "c"])
    k = TF_MIN[tf] * 60
    d = pd.DataFrame(a[:, :5], columns=["t", "o", "h", "l", "c"])
    d["b"] = (d.t // k) * k
    g = d.groupby("b", sort=True)
    return pd.DataFrame({"t": g.t.first().index.values, "o": g.o.first().values, "h": g.h.max().values, "l": g.l.min().values, "c": g.c.last().values})


def ema(x, n):
    return pd.Series(x).ewm(span=n, adjust=False).mean().values


def utc_day(t):
    return (np.asarray(t) // 86400).astype(np.int64)


# ---- one trade

def simulate(d, j0, entry, stop, target, side, day=None):
    """Walk from bar j0 (entry already happened at or inside it) until stop, target, the end of the day or of the data.
    Returns (exit index, exit price, how). A bar touching both counts as the stop; a gap past the stop exits at the open."""
    o, h, l, c = d["o"], d["h"], d["l"], d["c"]
    n = len(o)
    for j in range(j0, n):
        if day is not None and j > j0 and day[j] != day[j0]:
            return j - 1, c[j - 1], "fine giornata"
        if side > 0:
            if l[j] <= stop:
                return j, min(stop, o[j]) if j > j0 else stop, "stop"
            if h[j] >= target:
                return j, target, "obiettivo"
        else:
            if h[j] >= stop:
                return j, max(stop, o[j]) if j > j0 else stop, "stop"
            if l[j] <= target:
                return j, target, "obiettivo"
    return n - 1, c[n - 1], "fine dati"


def trade(d, sym, cfg, j0, entry, stop, target_r, side, day=None, t_signal=None):
    """A trade record in R, or None when the stop is too close to pay its own costs (no trader would take it)."""
    risk = (entry - stop) * side
    cost = cfg["cost_roundtrip_pct"][sym] / 100 * entry
    if risk <= 0 or risk < cfg["min_stop_in_costs"] * cost:
        return None
    target = entry + side * target_r * risk
    jx, px, how = simulate(d, j0, entry, stop, target, side, day)
    gross = (px - entry) * side / risk
    return {"symbol": sym, "t": float(d["t"][j0]), "side": side, "gross_r": gross, "net_r": gross - cost / risk, "how": how, "exit_i": jx}


def as_arrays(df):
    return {k: df[k].values for k in df.columns}


# ---- the strategies

def s1_macd(sym, cfg, p):
    d = as_arrays(bars(sym, p["tf"], cfg))
    c = d["c"]
    e = ema(c, p["ema"])
    f, s, sig = p["macd"]
    m = ema(c, f) - ema(c, s)
    sg = ema(m, sig)
    out, busy = [], -1
    for i in range(p["ema"], len(c) - 1):
        if i <= busy:
            continue
        up = m[i] > sg[i] and m[i - 1] <= sg[i - 1] and m[i] < 0 and sg[i] < 0 and c[i] > e[i]
        dn = m[i] < sg[i] and m[i - 1] >= sg[i - 1] and m[i] > 0 and sg[i] > 0 and c[i] < e[i]
        if up or dn:
            r = trade(d, sym, cfg, i + 1, d["o"][i + 1], e[i], p["target_r"], 1 if up else -1)
            if r:
                out.append(r)
                busy = r["exit_i"]
    return out


def s2_false_break(sym, cfg, p):
    d = as_arrays(bars(sym, p["tf"], cfg))
    ny = pd.to_datetime(d["t"], unit="s", utc=True).tz_convert("America/New_York")
    day = np.asarray(ny.year * 10000 + ny.month * 100 + ny.day)
    mins = np.asarray(ny.hour * 60 + ny.minute)
    a, b = (int(x[:2]) * 60 + int(x[3:]) for x in p["range_ny"])
    out = []
    starts = np.flatnonzero(np.r_[True, day[1:] != day[:-1]])
    ends = np.r_[starts[1:], len(day)]
    for s0, s1 in zip(starts, ends):
        rng = np.arange(s0, s1)[(mins[s0:s1] >= a) & (mins[s0:s1] < b)]
        if len(rng) < 0.8 * (b - a) / TF_MIN[p["tf"]]:
            continue
        rh, rl = d["h"][rng].max(), d["l"][rng].min()
        up_ext = dn_ext = None
        for i in range(rng[-1] + 1, s1 - 1):
            c = d["c"][i]
            if up_ext is not None:
                up_ext = max(up_ext, d["h"][i])
            if dn_ext is not None:
                dn_ext = min(dn_ext, d["l"][i])
            if up_ext is None and c > rh:
                up_ext = d["h"][i]
                continue
            if dn_ext is None and c < rl:
                dn_ext = d["l"][i]
                continue
            side, stop = (-1, up_ext) if up_ext is not None and rl < c < rh else (1, dn_ext) if dn_ext is not None and rl < c < rh else (0, None)
            if side:
                r = trade(d, sym, cfg, i + 1, c, stop, p["target_r"], side, day)
                if r:
                    out.append(r)
                break  # one trade a day
    return out


def s3_rsi(cfg, p):
    """Rayner Teo on SPY, daily, adjusted for dividends. Returns trades with net return and excess over holding SPY as long."""
    d = E.daily(E.read("tradfi", safe("SPY")))
    lo, hi = (pd.Timestamp(x, tz="UTC") for x in cfg["period_daily"])
    k = d.adjclose / d.close
    o, c = (d.open * k), d.adjclose
    rsi, sma = I.rsi(c, p["rsi"]), c.rolling(p["sma"]).mean()
    keep = (d.index >= lo) & (d.index < hi)
    o, c, rsi, sma, idx = o[keep].values, c[keep].values, rsi[keep].values, sma[keep].values, d.index[keep]
    drift = np.nanmean(o[1:] / o[:-1] - 1)  # SPY's average open-to-open day
    cost = cfg["cost_roundtrip_pct"]["SPY"] / 100
    out, i, n = [], 0, len(c)
    while i < n - 1:
        if not (rsi[i] < p["buy_below"] and c[i] > sma[i]):
            i += 1
            continue
        j0, k_ = i + 1, i + 1
        while k_ < n - 1:
            if rsi[k_] > p["sell_above"] or k_ - j0 + 1 >= p["max_days"] or c[k_] < sma[k_]:
                break
            k_ += 1
        exit_i = min(k_ + 1, n - 1)
        ret = o[exit_i] / o[j0] - 1 - cost
        out.append({"symbol": "SPY", "t": idx[j0].timestamp(), "side": 1, "net_ret": ret, "excess": ret - drift * (exit_i - j0), "days": int(exit_i - j0)})
        i = exit_i
    return out


def engulf(d, i):
    o, c = d["o"], d["c"]
    bull = c[i - 1] < o[i - 1] and c[i] > o[i] and o[i] <= c[i - 1] and c[i] >= o[i - 1]
    bear = c[i - 1] > o[i - 1] and c[i] < o[i] and o[i] >= c[i - 1] and c[i] <= o[i - 1]
    return 1 if bull else -1 if bear else 0


def s4_engulf(sym, cfg, p):
    d = as_arrays(bars(sym, p["tf"], cfg))
    e, rsi, day = ema(d["c"], p["ema"]), I.rsi(pd.Series(d["c"]), p["rsi"]).values, utc_day(d["t"])
    out, busy = [], -1
    for i in range(p["ema"], len(d["c"]) - 1):
        if i <= busy:
            continue
        g = engulf(d, i)
        side = 1 if g > 0 and d["c"][i] > e[i] and rsi[i] > 50 else -1 if g < 0 and d["c"][i] < e[i] and rsi[i] < 50 else 0
        if side and day[i + 1] == day[i]:
            r = trade(d, sym, cfg, i + 1, d["o"][i + 1], d["l"][i] if side > 0 else d["h"][i], p["target_r"], side, day)
            if r:
                out.append(r)
                busy = r["exit_i"]
    return out


def s5_ema(sym, cfg, p):
    d = as_arrays(bars(sym, p["tf"], cfg))
    o, h, l, c = d["o"], d["h"], d["l"], d["c"]
    e9, e15 = ema(c, p["ema"][0]), ema(c, p["ema"][1])
    tr = np.maximum(h - l, np.maximum(abs(h - np.r_[c[0], c[:-1]]), abs(l - np.r_[c[0], c[:-1]])))
    atr = pd.Series(tr).rolling(p["atr"]).mean().values
    day, k, w = utc_day(d["t"]), p["slope_bars"], p["entry_window_bars"]
    out, busy = [], -1
    for i in range(50, len(c) - w - 1):
        if i <= busy or not atr[i] > 0:
            continue
        rng, body = h[i] - l[i], abs(c[i] - o[i])
        strong = rng > 0 and body >= p["strong_body"] * rng
        up = strong and c[i] > o[i] and e9[i] > e15[i] and c[i] > e9[i] and c[i] > e15[i] and e9[i] - e9[i - k] > p["slope_atr"] * atr[i] and e15[i] - e15[i - k] > p["slope_atr"] * atr[i]
        dn = strong and c[i] < o[i] and e9[i] < e15[i] and c[i] < e9[i] and c[i] < e15[i] and e9[i - k] - e9[i] > p["slope_atr"] * atr[i] and e15[i - k] - e15[i] > p["slope_atr"] * atr[i]
        if not (up or dn):
            continue
        side = 1 if up else -1
        for j in range(i + 1, i + 1 + w):
            if day[j] != day[i]:
                break
            if (side > 0 and h[j] >= h[i]) or (side < 0 and l[j] <= l[i]):  # a stop order fills on a touch
                entry = max(o[j], h[i]) if side > 0 else min(o[j], l[i])
                r = trade(d, sym, cfg, j, entry, l[i] if side > 0 else h[i], p["target_r"], side, day)
                if r:
                    out.append(r)
                    busy = r["exit_i"]
                break
    return out


def s6_prev_day(sym, cfg, p):
    d = as_arrays(bars(sym, "1m", cfg))
    o, h, l, c = d["o"], d["h"], d["l"], d["c"]
    day = utc_day(d["t"])
    starts = np.flatnonzero(np.r_[True, day[1:] != day[:-1]])
    ends = np.r_[starts[1:], len(day)]
    out, busy = [], -1
    for n_ in range(1, len(starts)):
        p0, p1, s0, s1 = starts[n_ - 1], ends[n_ - 1], starts[n_], ends[n_]
        if day[s0] - day[p0] != 1:
            continue
        pdh, pdl = h[p0:p1].max(), l[p0:p1].min()
        cands = []
        for side, touch in ((-1, h[s0:s1] >= pdh), (1, l[s0:s1] <= pdl)):
            if not touch.any():
                continue
            k = s0 + int(np.argmax(touch))
            red = [r for r in range(k, min(k + p["wait_candle_bars"] + 1, s1 - 1)) if (c[r] < o[r] if side < 0 else c[r] > o[r])]
            if not red:
                continue
            r = red[0]
            for j in range(r + 1, min(r + 1 + p["entry_window_bars"], s1)):
                if (side < 0 and l[j] <= l[r]) or (side > 0 and h[j] >= h[r]):  # a stop order fills on a touch
                    entry = min(o[j], l[r]) if side < 0 else max(o[j], h[r])
                    stop = h[k:j + 1].max() if side < 0 else l[k:j + 1].min()
                    cands.append((j, entry, stop, side))
                    break
        for j, entry, stop, side in sorted(cands):
            if j <= busy:
                continue
            t = trade(d, sym, cfg, j, entry, stop, p["target_r"], side, day)
            if t:
                out.append(t)
                busy = t["exit_i"]
    return out


def fractals(h, l, k):
    """Swing highs and lows (k bars each side), with the index at which each becomes known (k bars later)."""
    n = len(h)
    sh, sl = [], []
    for i in range(k, n - k):
        if h[i] == h[i - k:i + k + 1].max():
            sh.append((i + k, h[i]))
        if l[i] == l[i - k:i + k + 1].min():
            sl.append((i + k, l[i]))
    return sh, sl


def trend_series(d1h, k):
    """+1 when the last two known 1h swing highs and lows both rise, −1 when both fall, 0 otherwise; per 1h bar."""
    sh, sl = fractals(d1h["h"], d1h["l"], k)
    tr = np.zeros(len(d1h["h"]), dtype=int)
    a = b = 0
    hs, ls = [], []
    for i in range(len(tr)):
        while a < len(sh) and sh[a][0] <= i:
            hs.append(sh[a][1]); a += 1
        while b < len(sl) and sl[b][0] <= i:
            ls.append(sl[b][1]); b += 1
        if len(hs) >= 2 and len(ls) >= 2:
            tr[i] = 1 if hs[-1] > hs[-2] and ls[-1] > ls[-2] else -1 if hs[-1] < hs[-2] and ls[-1] < ls[-2] else 0
    return tr


def s7_bos(sym, cfg, p):
    d = as_arrays(bars(sym, p["tf"], cfg))
    h1 = as_arrays(bars(sym, p["trend_tf"], cfg))
    tr1 = trend_series(h1, p["fractal"])
    # the trend known at a 5m bar is the one of the last 1h bar already closed
    pos = np.searchsorted(h1["t"] + 3600, d["t"] + 300, side="right") - 1
    trend = np.where(pos >= 0, tr1[np.clip(pos, 0, None)], 0)
    o, h, l, c = d["o"], d["h"], d["l"], d["c"]
    day, k, w = utc_day(d["t"]), p["fractal"], p["window_bars"]
    sh, sl = fractals(h, l, k)
    out, busy = [], -1
    ia = ib = 0
    last_h = last_l = None
    armed = None  # (side, level, armed_at, retested)
    for i in range(1, len(c) - 1):
        while ia < len(sh) and sh[ia][0] <= i:
            last_h = sh[ia][1]; ia += 1
        while ib < len(sl) and sl[ib][0] <= i:
            last_l = sl[ib][1]; ib += 1
        if armed and (i - armed[2] > w or day[i] != day[armed[2]]):
            armed = None
        if armed is None and i > busy:
            if trend[i] > 0 and last_h is not None and c[i] > last_h >= c[i - 1]:
                armed = [1, last_h, i, False]
            elif trend[i] < 0 and last_l is not None and c[i] < last_l <= c[i - 1]:
                armed = [-1, last_l, i, False]
            continue
        if armed is None or i <= busy:
            continue
        side, lvl = armed[0], armed[1]
        if not armed[3] and ((side > 0 and l[i] <= lvl < c[i]) or (side < 0 and h[i] >= lvl > c[i])):
            armed[3] = True
        if armed[3] and engulf(d, i) == side and day[i + 1] == day[i]:
            r = trade(d, sym, cfg, i + 1, o[i + 1], l[i] if side > 0 else h[i], p["target_r"], side, day)
            armed = None
            if r:
                out.append(r)
                busy = r["exit_i"]
    return out


RUN = {"S1": s1_macd, "S2": s2_false_break, "S4": s4_engulf, "S5": s5_ema, "S6": s6_prev_day, "S7": s7_bos}


def all_trades(cfg, log=print):
    out = {}
    for sid, p in cfg["strategies"].items():
        if sid == "S3":
            out[sid] = s3_rsi(cfg, p)
        else:
            out[sid] = [t for sym in p["symbols"] for t in RUN[sid](sym, cfg, p)]
        log(f"{sid}: {len(out[sid])} operazioni")
    return out


# ---- the test

def monthly(trades, key):
    s = pd.Series([t[key] for t in trades], index=pd.to_datetime([t["t"] for t in trades], unit="s", utc=True))
    return s.groupby(s.index.strftime("%Y-%m")).sum()


def summarize(sid, trades, cfg):
    key = "excess" if sid == "S3" else "net_r"
    if not trades:
        return {"trades": 0, "p": None}
    m = monthly(trades, key)
    p = float(stats.ttest_1samp(m.values, 0, alternative="greater").pvalue) if len(m) > 2 and m.std() > 0 else None
    win = float(np.mean([(t["net_ret"] if sid == "S3" else t["net_r"]) > 0 for t in trades]))
    row = {"trades": len(trades), "months": len(m), "win_rate": win, "p": p}
    if sid == "S3":
        row.update(mean_net_ret=float(np.mean([t["net_ret"] for t in trades])), mean_excess=float(np.mean([t["excess"] for t in trades])),
                   win_rate_2019=float(np.mean([t["net_ret"] > 0 for t in trades if t["t"] < pd.Timestamp("2020-01-01", tz="UTC").timestamp()])),
                   trades_2019=sum(t["t"] < pd.Timestamp("2020-01-01", tz="UTC").timestamp() for t in trades),
                   mean_excess_after_2019=float(np.mean([t["excess"] for t in trades if t["t"] >= pd.Timestamp("2020-01-01", tz="UTC").timestamp()] or [np.nan])))
    else:
        row.update(mean_gross_r=float(np.mean([t["gross_r"] for t in trades])), mean_net_r=float(np.mean([t["net_r"] for t in trades])),
                   total_net_r=float(np.sum([t["net_r"] for t in trades])),
                   by_symbol={s: {"trades": len(g), "mean_net_r": float(np.mean([t["net_r"] for t in g])), "win_rate": float(np.mean([t["net_r"] > 0 for t in g]))}
                              for s in cfg["strategies"][sid]["symbols"] if (g := [t for t in trades if t["symbol"] == s])},
                   exits={h: sum(t["how"] == h for t in trades) for h in ("stop", "obiettivo", "fine giornata", "fine dati")})
    return row


def holm(rows, alpha, min_trades):
    tested = sorted([(r["p"], sid) for sid, r in rows.items() if r.get("p") is not None and r["trades"] >= min_trades])
    m, stop = len(tested), False
    for k, (p, sid) in enumerate(tested):
        thr = alpha / (m - k)
        rows[sid]["holm_threshold"] = thr
        if not stop and p <= thr:
            rows[sid]["outcome"] = "supportata"
        else:
            stop = True
            rows[sid]["outcome"] = "non supportata"
    for sid, r in rows.items():
        r.setdefault("outcome", "non informativa")
    return rows


def pct(x, d=1):
    return f"{100 * x:+.{d}f}%".replace(".", ",").replace("-", "−")


def win(x):
    return f"{100 * x:.0f}%"


def rr(x):
    return f"{x:+.2f} R".replace(".", ",").replace("-", "−")


def report(rows, cfg, h):
    L = ["# v10: le strategie dei video YouTube più visti, sulla storia", "",
         f"Eseguito una volta sola il {datetime.now(timezone.utc):%d/%m/%Y} con `python -m bzd.v10 storico --confirm`, sulla configurazione `config/setups_v10.json` (SHA-256 `{h}`) fissata prima in `docs/PREREGISTRAZIONE_v10.md`.", "",
         "Ogni operazione è misurata in R (1 R = la distanza tra entrata e stop), al netto dei costi. «Supportata» vuol dire: guadagno medio al mese sopra zero, con la correzione di Holm sulle 7 strategie.", "",
         "| | Strategia | Operazioni | Vincenti | Media lorda | Media netta | Totale netto | Esito |", "|---|---|---:|---:|---:|---:|---:|---|"]
    for sid, p in cfg["strategies"].items():
        r = rows[sid]
        if sid == "S3":
            L.append(f"| {sid} | {p['name']} | {r['trades']} | {win(r.get('win_rate', 0))} | {pct(r.get('mean_net_ret', 0), 2)} a operazione | {pct(r.get('mean_excess', 0), 2)} oltre il tenere SPY | – | {r['outcome']} |")
        else:
            L.append(f"| {sid} | {p['name']} | {r['trades']} | {win(r.get('win_rate', 0))} | {rr(r.get('mean_gross_r', 0))} | {rr(r.get('mean_net_r', 0))} | {rr(r.get('total_net_r', 0))} | {r['outcome']} |")
    L += ["", "## Per mercato", "", "| | Mercato | Operazioni | Vincenti | Media netta |", "|---|---|---:|---:|---:|"]
    for sid in cfg["strategies"]:
        for s, b in (rows[sid].get("by_symbol") or {}).items():
            L.append(f"| {sid} | {cfg['symbols_intraday'][s]} | {b['trades']} | {win(b['win_rate'])} | {rr(b['mean_net_r'])} |")
    r3 = rows["S3"]
    L += ["", "## Rayner Teo, il suo periodo e dopo", "",
          f"Fino al 2019 (il periodo del suo test, 1996–2019): {r3.get('trades_2019')} operazioni, {win(r3.get('win_rate_2019', 0))} vincenti (lui dichiara 36 e 88,89%). "
          f"Dal 2020 il guadagno medio oltre il tenere SPY è {pct(r3.get('mean_excess_after_2019', 0), 2)} a operazione.", "",
          "## Cosa non è stato testato", ""] + [f"- `{v}`: {why}" for v, why in cfg["not_tested"].items()]
    return "\n".join(L) + "\n"


def run(confirm=False, log=print):
    cfg = load_config()
    h = config_hash()
    if h not in DOC.read_text():
        raise SystemExit("lo SHA della configurazione non è nella pre-registrazione: niente test")
    if RESULTS.exists():
        raise SystemExit("v10 è già stato eseguito: si fa una volta sola")
    if not confirm:
        raise SystemExit("aggiungi --confirm: il test si fa una volta sola")
    trades = all_trades(cfg, log)
    rows = holm({sid: summarize(sid, t, cfg) for sid, t in trades.items()}, cfg["alpha"], cfg["min_trades"])
    RESULTS.write_text(json.dumps({"config_sha256": h, "run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "results": rows}, indent=1, ensure_ascii=False))
    REPORT.write_text(report(rows, cfg, h))
    return rows


def count(cfg=None):
    cfg = cfg or load_config()
    for sym in cfg["symbols_intraday"]:
        a = minutes(sym, cfg)
        print(f"{sym}: {len(a):,} minuti" + (f", dal {datetime.fromtimestamp(a[0, 0], timezone.utc):%Y-%m-%d} al {datetime.fromtimestamp(a[-1, 0], timezone.utc):%Y-%m-%d}" if len(a) else ""))
    d = E.daily(E.read("tradfi", safe("SPY")))
    print(f"SPY: {len(d)} giorni dal {d.index[0]:%Y-%m-%d}")


def main(argv):
    cmd = argv[0] if argv else ""
    if cmd == "conta":
        count()
        return 0
    if cmd == "resoconto":  # rewrite the report from the saved results, without running anything again
        saved = json.loads(RESULTS.read_text())
        REPORT.write_text(report(saved["results"], load_config(), saved["config_sha256"]))
        return 0
    if cmd == "storico":
        rows = run("--confirm" in argv)
        for sid, r in rows.items():
            print(sid, r["outcome"], r["trades"], r.get("mean_net_r", r.get("mean_excess")), r.get("p"))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
