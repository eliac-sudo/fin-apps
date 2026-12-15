import numpy as np
import pandas as pd

from bzd import analista as A
from bzd import indicators as I


def bars(n=200, seed=1, trend=.002):
    r = np.random.default_rng(seed)
    c = 100 * np.exp(np.cumsum(trend + r.normal(0, .01, n)))
    o = np.r_[c[0], c[:-1]]
    h, l = np.maximum(o, c) * 1.005, np.minimum(o, c) * .995
    return pd.DataFrame({"open": o, "high": h, "low": l, "close": c, "volume": r.uniform(1e3, 2e3, n)}, index=pd.date_range("2026-01-01", periods=n, freq="D", tz="UTC"))


def test_extended_indicators_read_a_rising_market():
    e = I.extended(bars(), 252)
    assert e["cross50_200"] > 0 and e["ichimoku"] >= 0 and e["supertrend"] > 0
    assert 0 <= e["stoch"] <= 100 and -100 <= e["williams"] <= 0 and 0 <= e["mfi"] <= 100 and 0 <= e["adx"] <= 100
    assert e["roc60"] > 0 and e["from_high"] <= 0 <= e["from_low"]
    assert e["squeeze"] in (0.0, 1.0)


def test_extended_skips_volume_when_there_is_none():
    d = bars().assign(volume=0.0)
    e = I.extended(d, 252)
    assert "mfi" not in e and "obv" not in e and "rsi" not in e  # RSI comes from read_frame, not from here


def test_screen_keeps_lines_on_the_bars_and_drops_invented_ones():
    d = bars(140, trend=0)
    lo_i = int(np.argmin(d.low.values[:70])); lo_j = 70 + int(np.argmin(d.low.values[70:]))
    out = {"linee": [
        {"tipo": "supporto", "da": lo_i, "prezzo_da": float(d.low.iloc[lo_i]), "a": lo_j, "prezzo_a": 1.0, "nota": ""},
        {"tipo": "resistenza", "da": 10, "prezzo_da": float(d.high.max()) * 3, "a": 20, "prezzo_a": 0, "nota": ""},
        {"tipo": "trendline rialzista", "da": 5, "prezzo_da": 100.0, "a": 500, "prezzo_a": 101.0, "nota": ""}],
        "figure": [{"nome": "doppio minimo", "da": 3, "a": 300, "stato": "completata", "livello": 100.0, "nota": ""}],
        "candele": [{"barra": 139, "nome": "doji", "nota": ""}, {"barra": 10, "nome": "martello", "nota": ""}],
        "divergenze": [], "da_guardare": [{"livello": float(d.close.iloc[-1]), "perche": ""}, {"livello": -5.0, "perche": ""}]}
    s = A.screen(out, d)
    assert len(s["linee"]) == 1 and s["linee"][0]["prezzo_a"] == s["linee"][0]["prezzo_da"] and s["linee"][0]["tocchi"] >= 2
    assert s["figure"] == [] and [c["barra"] for c in s["candele"]] == [139] and len(s["da_guardare"]) == 1
    assert s["scartati"] == 2 + 1 + 1 + 1


def test_reading_needs_a_known_timeframe():
    assert "error" in A.read("BTC", "5m")


def test_three_day_frame_leaves_the_other_levels_alone():
    from bzd import technicals as K
    f = K.frames_from(bars(900, seed=3, trend=.0005))
    assert "3d" in f
    with_3d = K.analyze(None, f)
    without = K.analyze(None, {k: v for k, v in f.items() if k != "3d"})
    for tf in ("1d", "1w"):
        assert [x["price"] for x in with_3d[tf]["supports"] + with_3d[tf]["resistances"]] == [x["price"] for x in without[tf]["supports"] + without[tf]["resistances"]]
    assert with_3d["3d"]["supports"] or with_3d["3d"]["resistances"]


def test_weekly_round_covers_4h_only_on_crypto():
    from bzd import technicals as K
    jobs = [(m, tf) for m in A.MAIN for tf in A.ROUND_FRAMES if tf != "4h" or m in K.CRYPTO]
    assert len(jobs) == 33 and ("BTC", "4h") in jobs and ("GC=F", "4h") not in jobs
