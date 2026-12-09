import numpy as np
import pandas as pd

from bzd import v16


def series(days, start=100.0, step=0.0):
    return pd.Series([start * (1 + step) ** i for i in range(len(days))], index=days)


def test_flat_prices_earn_only_funding_minus_costs():
    days = pd.bdate_range("2026-03-02", "2026-03-31")
    under = series(days)
    hours = pd.date_range("2026-02-20", "2026-04-02", freq="h", tz="UTC")
    fund = pd.Series(0.0000125, index=hours)  # 11% a year
    cand = pd.Series(100.0, index=hours)
    tb = pd.Series(0.0, index=pd.date_range("2026-02-01", "2026-04-30", tz="UTC"))
    d = v16.daily(fund, cand, under, tb, days[0], days[-1])
    assert len(d) == len(days) - 1
    yearly = d.funding.sum() * 365 / (days[-1] - days[0]).days
    assert abs(yearly - 0.0000125 * 24 * 365 / v16.LEV) < 1e-3
    assert np.allclose(d.basis, 0)
    assert (d.total < d.funding).all()


def test_hedge_cancels_the_price_move():
    days = pd.bdate_range("2026-03-02", "2026-03-20")
    under = series(days, step=0.01)
    hours = pd.date_range("2026-02-20", "2026-04-02", freq="h", tz="UTC")
    closes = {v16.us_close(d) - pd.Timedelta(hours=1): under[d] for d in days}
    cand = pd.Series(closes)
    fund = pd.Series(0.0, index=hours)
    tb = pd.Series(0.0, index=pd.date_range("2026-02-01", "2026-04-30", tz="UTC"))
    d = v16.daily(fund, cand, under, tb, days[0], days[-1])
    assert np.allclose(d.basis, 0) and np.allclose(d.gap, 0)


def test_us_close_follows_daylight_saving():
    assert v16.us_close(pd.Timestamp("2026-01-05")).hour == 21
    assert v16.us_close(pd.Timestamp("2026-07-06")).hour == 20


def test_holm():
    assert v16.holm({"H1": 0.01, "H2": 0.04}, 0.05) == {"H1": True, "H2": True}
    assert v16.holm({"H1": 0.03, "H2": 0.04}, 0.05) == {"H1": False, "H2": False}
