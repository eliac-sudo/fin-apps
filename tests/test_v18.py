import numpy as np
import pandas as pd

from bzd import v18


def test_tom_flags():
    days = pd.bdate_range("2026-01-01", "2026-02-10")
    f = dict(zip(days.strftime("%m-%d"), v18.tom_flags(days)))
    assert f["01-30"] and f["02-02"] and f["02-03"] and f["02-04"]
    assert not f["01-29"] and not f["02-05"] and not f["01-27"]


def test_tsmom_long_in_uptrend_short_in_downtrend():
    days = pd.bdate_range("2015-01-01", "2018-12-31")
    rng = np.random.default_rng(0)
    up = 100 * np.cumprod(1 + 0.001 + rng.normal(0, 0.005, len(days)))
    down = 100 * np.cumprod(1 - 0.001 + rng.normal(0, 0.005, len(days)))
    prices = pd.DataFrame({"UP": up, "DOWN": down}, index=days)
    rf = pd.Series(0.0, index=days)
    s = v18.tsmom(prices, rf)
    assert len(s) > 30 and s.mean() > 0.005


def test_tsmom_random_walk_is_about_zero():
    days = pd.bdate_range("2000-01-01", "2020-12-31")
    rng = np.random.default_rng(3)
    prices = pd.DataFrame({k: 100 * np.cumprod(1 + rng.normal(0, 0.01, len(days))) for k in "ABCDEFGH"}, index=days)
    s = v18.tsmom(prices, pd.Series(0.0, index=days))
    assert abs(s.mean() * 12) < 0.03
