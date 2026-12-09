import numpy as np
import pandas as pd

from bzd import v20, v21


def test_v20_opens_when_hyperliquid_pays_more_and_collects_the_difference():
    hours = pd.date_range("2025-01-01", "2025-02-15", freq="h", tz="UTC")
    fh = pd.Series(0.0001, index=hours)  # 87.6% a year
    fb = pd.Series(0.0001, index=pd.date_range("2025-01-01", "2025-02-15", freq="8h", tz="UTC"))  # 11% a year
    days = pd.date_range("2025-01-10", "2025-02-10", freq="D", tz="UTC")
    px = pd.Series(100.0, index=pd.date_range("2024-12-01", "2025-03-01", freq="D", tz="UTC"))
    d = v20.simulate(fh, fb, px, px, days)
    assert (d.pos == 1).all()
    assert abs(d.r.iloc[1] - (24 * 0.0001 - 3 * 0.0001)) < 1e-12
    assert abs(d.r.iloc[0] - (24 * 0.0001 - 3 * 0.0001 - 0.002)) < 1e-12


def test_v20_flat_when_spread_is_small():
    hours = pd.date_range("2025-01-01", "2025-02-15", freq="h", tz="UTC")
    f = pd.Series(0.00001, index=hours)
    days = pd.date_range("2025-01-10", "2025-01-20", freq="D", tz="UTC")
    px = pd.Series(1.0, index=pd.date_range("2024-12-01", "2025-03-01", freq="D", tz="UTC"))
    d = v20.simulate(f, f, px, px, days)
    assert (d.pos == 0).all() and (d.r == 0).all()


def test_v21_weekend_event():
    q = pd.DataFrame({"open": [100.0, 103.0], "close": [100.0, 104.03]}, index=pd.to_datetime(["2026-06-05", "2026-06-08"]))
    cand = pd.Series({v21.ny(pd.Timestamp("2026-06-05"), 15): 100.0, v21.ny(pd.Timestamp("2026-06-08"), 8): 103.0})
    (d1, w, m, gap), = v21.events("X", q, cand)
    assert abs(w - 0.03) < 1e-12 and abs(m - 0.01) < 1e-9 and abs(gap - 0.03) < 1e-12
