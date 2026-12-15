"""Descriptive indicators and option metrics. Rolling values use data up to each bar only. None of this enters the frozen score."""
import bisect, gzip, json, math, os, re
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from .recorder import BASE


def rsi(close, n=14):
    """Wilder's RSI."""
    d = close.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    down = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    out = 100 - 100 / (1 + up / down)
    return out.where(down != 0, 100.0).where(up.notna())


def sma_distance(close, n):
    """Percent distance of the close from its moving average."""
    return close / close.rolling(n).mean() - 1


def vwap_distance(d, n, volume="volume"):
    """Percent distance of the close from a rolling VWAP, using typical price."""
    typical = (d.high + d.low + d.close) / 3
    v = d[volume].fillna(0)
    denom = v.rolling(n).sum()
    return d.close / ((typical * v).rolling(n).sum() / denom).where(denom > 0) - 1


def past_percentile(s, min_periods=100):
    """Percentile of each value among strictly earlier values, 0 to 100."""
    v, out = s.values.astype(float), np.full(len(s), np.nan)
    hist = []
    for i, x in enumerate(v):
        if not np.isnan(x):
            if len(hist) >= min_periods:
                out[i] = 100 * bisect.bisect_left(hist, x) / len(hist)
            bisect.insort(hist, x)
    return pd.Series(out, index=s.index)


INVERSION_MARGIN = 1.05  # small gaps between two single strikes are noise


def norm_cdf(x):
    return .5 * (1 + math.erf(x / math.sqrt(2)))


def bs_greeks(spot, strike, years, iv, is_call):
    """Black-Scholes delta and gamma, with zero rates. Returns None for unusable inputs."""
    if min(spot, strike, years, iv) <= 0:
        return None
    sq = iv * math.sqrt(years)
    d1 = (math.log(spot / strike) + .5 * iv * iv * years) / sq
    pdf = math.exp(-.5 * d1 * d1) / math.sqrt(2 * math.pi)
    return (norm_cdf(d1) if is_call else norm_cdf(d1) - 1), pdf / (spot * sq)


def option_metrics(rows, spot, now, multiplier):
    """rows: dicts with strike, expiry (datetime), is_call, iv, oi, volume.

    GEX is dollars of gamma per 1% move, with two conventions, because who is long or short is an assumption:
    `gex_call_long` assumes dealers are long calls and short puts; `gex_all_short` assumes they are short everything.
    """
    good = []
    for r in rows:
        years = (r["expiry"] - now).total_seconds() / (365.25 * 86400)
        g = bs_greeks(spot, r["strike"], years, r["iv"], r["is_call"]) if r["iv"] else None
        if g:
            good.append({**r, "days": years * 365.25, "delta": g[0], "gamma": g[1]})
    if not good:
        return None
    unit = sum(x["gamma"] * x["oi"] * multiplier * spot * spot * .01 * (1 if x["is_call"] else -1) for x in good)
    all_short = -sum(x["gamma"] * x["oi"] * multiplier * spot * spot * .01 for x in good)

    def atm_iv(target):
        exps = sorted({x["expiry"] for x in good if x["days"] >= 2}, key=lambda e: abs((e - now).days - target))
        if not exps:
            return None, None
        e = exps[0]
        chain = [x for x in good if x["expiry"] == e]
        return min(chain, key=lambda x: abs(x["strike"] - spot))["iv"], e

    iv30, e30 = atm_iv(30)
    iv7, e7 = atm_iv(7)
    skew = None
    if e30:
        # An option nobody bids for has a made-up IV: on illiquid chains that alone created a false 12-point skew.
        chain = [x for x in good if x["expiry"] == e30 and x.get("bid", 1) > 0]
        puts, calls = [x for x in chain if not x["is_call"]], [x for x in chain if x["is_call"]]
        if puts and calls:
            p = min(puts, key=lambda x: abs(x["delta"] + .25))
            c = min(calls, key=lambda x: abs(x["delta"] - .25))
            if abs(p["delta"] + .25) < .1 and abs(c["delta"] - .25) < .1:
                skew = p["iv"] - c["iv"]
    oi_c, oi_p = sum(x["oi"] for x in good if x["is_call"]), sum(x["oi"] for x in good if not x["is_call"])
    return {"contracts": len(good), "spot": spot, "iv_30d": iv30, "iv_7d": iv7, "term_inverted": bool(iv7 and iv30 and e7 != e30 and iv7 > iv30 * INVERSION_MARGIN),
            "skew_25d": skew, "put_call_oi": oi_p / oi_c if oi_c else None, "gex_call_long": unit, "gex_all_short": all_short}


def parse_cboe(data):
    d, rows = data["data"], []
    symbol = str(d.get("symbol", "")).lstrip("_")
    for o in d["options"]:
        m = re.search(r"^(.*?)(\d{6})([CP])(\d{8})$", o["option"])
        if m and (not symbol or m.group(1) == symbol):  # other roots, such as B1SPY, aren't standard contracts on this underlying
            m = re.search(r"(\d{6})([CP])(\d{8})$", o["option"])
            rows.append({"strike": int(m.group(3)) / 1000, "expiry": datetime.strptime(m.group(1), "%y%m%d").replace(hour=20, tzinfo=timezone.utc), "is_call": m.group(2) == "C",
                         "iv": float(o.get("iv") or 0), "oi": float(o.get("open_interest") or 0), "volume": float(o.get("volume") or 0), "bid": float(o.get("bid") or 0)})
    return rows, float(d["current_price"]), 100


def parse_deribit(data):
    rows, spot = [], None
    for o in data["result"]:
        m = re.match(r"\w+-(\d{1,2}[A-Z]{3}\d{2})-(\d+)-([CP])$", o["instrument_name"])
        if m and o.get("mark_iv"):
            spot = o.get("underlying_price") or o.get("estimated_delivery_price") or spot
            rows.append({"strike": float(m.group(2)), "expiry": datetime.strptime(m.group(1).title(), "%d%b%y").replace(hour=8, tzinfo=timezone.utc), "is_call": m.group(3) == "C",
                         "iv": o["mark_iv"] / 100, "oi": float(o.get("open_interest") or 0), "volume": float(o.get("volume") or 0)})
    return rows, spot, 1


OPTION_SOURCES = {"SPY": ("opt_cboe_spy", parse_cboe), "GLD": ("opt_cboe_gld", parse_cboe), "TLT": ("opt_cboe_tlt", parse_cboe), "USO": ("opt_cboe_uso", parse_cboe), "FXE": ("opt_cboe_fxe", parse_cboe),
                  "BTC": ("opt_deribit_btc", parse_deribit), "ETH": ("opt_deribit_eth", parse_deribit)}


def latest_options(name, root=None):
    """Metrics from the newest saved chain, or None. Time to expiry counts from the snapshot, not from today."""
    job, parse = OPTION_SOURCES[name]
    base = Path(root or os.environ.get("BZD_DATA", BASE / "data")) / "raw" / job
    files = sorted(base.glob("*/*.gz"), key=lambda p: (p.parent.name, p.name))
    if not files:
        return None
    now = datetime.strptime(files[-1].parent.name + files[-1].name[:7], "%Y-%m-%d%H%M%SZ").replace(tzinfo=timezone.utc)
    rows, spot, mult = parse(json.load(gzip.open(files[-1])))
    if not rows or not spot:
        return None
    m = option_metrics(rows, spot, now, mult)
    return {**m, "snapshot": now.isoformat(), "file": str(files[-1].relative_to(base.parent.parent))} if m else None


# --- The wider set of classic indicators for the Analisi tecnica tab (added 15 Dec 2026). Each is the last bar's value, described in
# the app; none is tested as a signal. Standard parameters, as charting sites use them.

def _wilder(s, n):
    return s.ewm(alpha=1 / n, adjust=False, min_periods=n).mean()


def _true_range(d):
    prev = d.close.shift()
    return pd.concat([d.high - d.low, (d.high - prev).abs(), (d.low - prev).abs()], axis=1).max(axis=1)


def adx(d, n=14):
    """(ADX, +DI, -DI), Wilder."""
    up, down = d.high.diff(), -d.low.diff()
    plus = pd.Series(np.where((up > down) & (up > 0), up, 0.0), index=d.index)
    minus = pd.Series(np.where((down > up) & (down > 0), down, 0.0), index=d.index)
    tr = _wilder(_true_range(d), n)
    pdi, mdi = 100 * _wilder(plus, n) / tr, 100 * _wilder(minus, n) / tr
    dx = 100 * (pdi - mdi).abs() / (pdi + mdi).replace(0, np.nan)
    return _wilder(dx, n), pdi, mdi


def supertrend(d, n=10, mult=3.0):
    """+1 while the close holds above the lower band, -1 below the upper one; and the band now in force."""
    a = _wilder(_true_range(d), n).values
    mid = ((d.high + d.low) / 2).values
    c = d.close.values
    up_b, lo_b = mid + mult * a, mid - mult * a
    direction, line = np.full(len(c), np.nan), np.full(len(c), np.nan)
    fu, fl, dirn = np.nan, np.nan, 1
    for i in range(len(c)):
        if np.isnan(a[i]):
            continue
        fu = up_b[i] if np.isnan(fu) or up_b[i] < fu or c[i - 1] > fu else fu
        fl = lo_b[i] if np.isnan(fl) or lo_b[i] > fl or c[i - 1] < fl else fl
        dirn = 1 if c[i] > fu else -1 if c[i] < fl else dirn
        direction[i], line[i] = dirn, fl if dirn == 1 else fu
    return pd.Series(direction, index=d.index), pd.Series(line, index=d.index)


def psar(d, step=.02, top=.2):
    """Parabolic SAR."""
    h, l = d.high.values, d.low.values
    out = np.full(len(h), np.nan)
    if len(h) < 3:
        return pd.Series(out, index=d.index)
    rising, sar, ep, af = h[1] > h[0], l[0], h[0], step
    if not rising:
        sar, ep = h[0], l[0]
    for i in range(1, len(h)):
        sar = sar + af * (ep - sar)
        if rising:
            sar = min(sar, l[i - 1], l[i - 2] if i > 1 else l[i - 1])
            if l[i] < sar:
                rising, sar, ep, af = False, ep, l[i], step
            elif h[i] > ep:
                ep, af = h[i], min(af + step, top)
        else:
            sar = max(sar, h[i - 1], h[i - 2] if i > 1 else h[i - 1])
            if h[i] > sar:
                rising, sar, ep, af = True, ep, h[i], step
            elif l[i] < ep:
                ep, af = l[i], min(af + step, top)
        out[i] = sar
    return pd.Series(out, index=d.index)


def wma(s, k):
    w = np.arange(1, k + 1, dtype=float)
    v = np.convolve(s.values.astype(float), w[::-1] / w.sum(), mode="full")[:len(s)]
    v[:k - 1] = np.nan
    return pd.Series(v, index=s.index)


def hull(c, n=20):
    return wma(2 * wma(c, n // 2) - wma(c, n), int(np.sqrt(n)))


def extended(d, bars_per_year):
    """{key: last value} of about 30 indicators on these bars. Volume ones only when the bars carry a real volume."""
    d = d.tail(max(500, bars_per_year + 30))  # enough history for every average to settle; the last value is all we keep
    c, h, l = d.close, d.high, d.low
    last = lambda s: None if s is None or not len(s) or pd.isna(s.iloc[-1]) else float(s.iloc[-1])
    pct = lambda a, b: 100 * (a / b - 1)
    out = {}
    # Trend
    sma50, sma200 = c.rolling(50).mean(), c.rolling(200).mean()
    out["cross50_200"] = last(pct(sma50, sma200))
    ax, pdi, mdi = adx(d)
    out["adx"], out["di"] = last(ax), last(pdi - mdi)
    if len(d) >= 26:  # Aroon: bars since the 25-bar high against bars since the low
        hw, lw = h.values[-26:], l.values[-26:]
        hi_age, lo_age = int(np.argmax(hw[::-1])), int(np.argmin(lw[::-1]))  # the latest bar of a tie counts
        out["aroon"] = 100 * ((25 - hi_age) - (25 - lo_age)) / 25
    tenkan = (h.rolling(9).max() + l.rolling(9).min()) / 2
    kijun = (h.rolling(26).max() + l.rolling(26).min()) / 2
    span_a, span_b = ((tenkan + kijun) / 2).shift(26), ((h.rolling(52).max() + l.rolling(52).min()) / 2).shift(26)
    top, bot = pd.concat([span_a, span_b], axis=1).max(axis=1), pd.concat([span_a, span_b], axis=1).min(axis=1)
    cloud = pd.Series(np.where(c > top, pct(c, top), np.where(c < bot, pct(c, bot), 0.0)), index=d.index).where(top.notna())
    out["ichimoku"] = last(cloud)
    out["psar"] = last(pct(c, psar(d)))
    sd, sl = supertrend(d)
    out["supertrend"] = last(sd * pct(c, sl).abs())
    hm = hull(c, 20)
    out["hull"] = last(100 * (hm / hm.shift(1) - 1))
    if len(d) >= 20:  # straight line through the last 20 closes: slope in % a bar, and how well it fits
        x, y = np.arange(20), c.values[-20:]
        out["regslope"] = float(np.polyfit(x, y, 1)[0] / y.mean() * 100) if y.mean() else None
        out["r2"] = float(np.corrcoef(x, y)[0, 1] ** 2) if y.std() else None
    out["donchian"] = last(100 * (c - l.rolling(20).min()) / (h.rolling(20).max() - l.rolling(20).min()).replace(0, np.nan))
    yr = min(len(d), bars_per_year)
    out["from_high"], out["from_low"] = last(pct(c, h.rolling(yr, min_periods=yr // 2).max())), last(pct(c, l.rolling(yr, min_periods=yr // 2).min()))
    # Momentum
    ll, hh = l.rolling(14).min(), h.rolling(14).max()
    k = 100 * (c - ll) / (hh - ll).replace(0, np.nan)
    out["stoch"] = last(k.rolling(3).mean())
    out["williams"] = last(-100 * (hh - c) / (hh - ll).replace(0, np.nan))
    r = rsi(c)
    out["stochrsi"] = last(100 * ((r - r.rolling(14).min()) / (r.rolling(14).max() - r.rolling(14).min()).replace(0, np.nan)).rolling(3).mean())
    tp = (h + l + c) / 3
    if len(d) >= 20:
        w = tp.values[-20:]
        mad = np.mean(np.abs(w - w.mean()))
        out["cci"] = float((w[-1] - w.mean()) / (.015 * mad)) if mad else None
    out["roc10"], out["roc60"] = last(pct(c, c.shift(10))), last(pct(c, c.shift(60)))
    e12, e26 = c.ewm(span=12, adjust=False).mean(), c.ewm(span=26, adjust=False).mean()
    out["ppo"] = last(pct(e12, e26))
    med = (h + l) / 2
    out["ao"] = last(100 * (med.rolling(5).mean() - med.rolling(34).mean()) / c)
    bp, tr = c - pd.concat([l, c.shift()], axis=1).min(axis=1), _true_range(d)
    avg = lambda n: bp.rolling(n).sum() / tr.rolling(n).sum().replace(0, np.nan)
    out["uo"] = last(100 * (4 * avg(7) + 2 * avg(14) + avg(28)) / 7)
    e1 = c.ewm(span=15, adjust=False).mean(); e2 = e1.ewm(span=15, adjust=False).mean(); e3 = e2.ewm(span=15, adjust=False).mean()
    out["trix"] = last(100 * (e3 / e3.shift(1) - 1))
    m = c.diff()
    tsi = 100 * m.ewm(span=25, adjust=False).mean().ewm(span=13, adjust=False).mean() / m.abs().ewm(span=25, adjust=False).mean().ewm(span=13, adjust=False).mean().replace(0, np.nan)
    out["tsi"] = last(tsi)
    # Volatility
    mid, sd20 = c.rolling(20).mean(), c.rolling(20).std()
    out["bbwidth"] = last(100 * 4 * sd20 / mid)
    win = min(len(d), 250)
    out["bbwidth_pct"] = last((4 * sd20 / mid).rolling(win, min_periods=min(60, win)).rank(pct=True) * 100)
    katr = _wilder(tr, 20)
    kmid = c.ewm(span=20, adjust=False).mean()
    out["keltner"] = last((c - kmid) / (2 * katr).replace(0, np.nan))
    out["squeeze"] = last(((mid + 2 * sd20 < kmid + 1.5 * katr) & (mid - 2 * sd20 > kmid - 1.5 * katr)).astype(float).where(katr.notna()))
    out["hvol"] = last(np.log(c).diff().rolling(20).std() * np.sqrt(bars_per_year) * 100)
    # Volume, when it is real
    if "volume" in d and (d.volume.fillna(0).tail(30) > 0).mean() > .8:
        v = d.volume.fillna(0)
        obv = (np.sign(c.diff()).fillna(0) * v).cumsum()
        out["obv"] = last((obv - obv.shift(20)) / v.rolling(20).mean().replace(0, np.nan))
        mf = tp * v
        pos, neg = mf.where(tp > tp.shift(), 0).rolling(14).sum(), mf.where(tp < tp.shift(), 0).rolling(14).sum()
        out["mfi"] = last(100 - 100 / (1 + pos / neg.replace(0, np.nan)))
        mfm = ((c - l) - (h - c)) / (h - l).replace(0, np.nan)
        out["cmf"] = last((mfm * v).rolling(20).sum() / v.rolling(20).sum().replace(0, np.nan))
        out["relvol"] = last(v / v.rolling(20).mean().replace(0, np.nan))
    return {k: (round(v, 4) if v is not None and np.isfinite(v) else None) for k, v in out.items()}
