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


def zigzag_bars(points, per=8, seed=0):
    """Bars that walk straight between the given closes, with a little noise, so the pivots are known."""
    r = np.random.default_rng(seed)
    c = np.concatenate([np.linspace(a, b, per, endpoint=False) for a, b in zip(points[:-1], points[1:])] + [[points[-1]]])
    c = c + r.normal(0, .05, len(c))
    o = np.r_[c[0], c[:-1]]
    return pd.DataFrame({"open": o, "high": np.maximum(o, c) + .1, "low": np.minimum(o, c) - .1, "close": c},
                        index=pd.date_range("2026-01-01", periods=len(c), freq="D", tz="UTC"))


def test_code_finds_a_double_top_and_its_objective():
    from bzd import disegni as D
    d = zigzag_bars([80, 100, 90, 100.5, 85, 84])
    out = D.draw(d.open.values, d.high.values, d.low.values, d.close.values)
    tops = [x for x in out["items"] if x["tipo"] == "doppio massimo"]
    assert tops and tops[0]["state"] == "confermata"
    assert abs(tops[0]["target"] - (90 - (100.6 - 90))) < 1.5  # valley minus the height


def test_code_finds_a_rising_trendline_through_real_lows():
    from bzd import disegni as D
    d = zigzag_bars([80, 90, 84, 95, 89, 100, 94, 105])
    out = D.draw(d.open.values, d.high.values, d.low.values, d.close.values)
    up = [x for x in out["items"] if x["tipo"] == "trendline rialzista"]
    assert up and up[0]["touches"] >= 3 and up[0]["state"] == "valida"
    lows = {p["id"]: p for p in out["pivots"] if p["kind"] == "L"}
    assert all(pid in lows for pid in up[0]["pivots"])


def test_apply_keeps_only_known_drawings_and_checks_extra_lines():
    from bzd import disegni as D
    d = zigzag_bars([80, 90, 84, 95, 89, 100, 94, 105])
    dr = D.draw(d.open.values, d.high.values, d.low.values, d.close.values)
    lows = [p["id"] for p in dr["pivots"] if p["kind"] == "L" and not p.get("open")]
    highs = [p["id"] for p in dr["pivots"] if p["kind"] == "H"]
    first = dr["items"][0]["id"]
    out = {"tendenza": {"primaria": "rialzo", "secondaria": "rialzo", "fase": "Sale (barra 3)."}, "principale": "D99",
           "scelti": [{"id": first, "nota": f"La linea {first} tiene (P1, P3)."}, {"id": "D99", "nota": "inventato"}],
           "linee_extra": [{"tipo": "trendline rialzista", "da": lows[0], "a": lows[-1], "nota": ""}, {"tipo": "supporto", "da": highs[0], "a": highs[-1], "nota": ""}],
           "da_guardare": [{"id": first, "perche": "conta"}, {"id": "D77", "perche": "no"}], "commento": f"Vedi {first}.", "cautela": "poco"}
    r = A.apply(out, dr, d)
    ids = [x["id"] for x in r["disegni"]]
    assert ids[0] == first and "D99" not in ids and r["principale"] == first
    assert "X1" in ids and r["scartati"] == 2  # the unknown id and the 'support' through highs
    assert "D" not in r["commento"].replace("Vedi", "") and "P1" not in r["disegni"][0]["nota"] and r["disegni"][0]["nota"].startswith("La linea (n. 1)")
    assert [w["id"] for w in r["da_guardare"]] == [first]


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
