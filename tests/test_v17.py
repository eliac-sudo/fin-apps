import numpy as np
import pandas as pd

from bzd import v17


def test_last_friday_and_contract_names():
    assert v17.last_friday(2019, 6).day == 28
    assert v17.last_friday(2026, 9).day == 25
    q = v17.quarters("2019-06", "2019-09")
    assert [(e.date().isoformat(), p.date().isoformat()) for e, p in q] == [("2019-06-28", "2019-03-29"), ("2019-09-27", "2019-06-28")]


def test_carry_longs_high_rates_shorts_low():
    months = pd.date_range("2020-01-31", periods=4, freq="ME")
    fx = pd.DataFrame({c: 1.0 for c in v17.FX if c != "USD"}, index=months)
    fx["AUD"] = [1.0, 1.1, 1.21, 1.331]  # high-rate currency rises 10% a month
    rates = pd.DataFrame({c: 1.0 for c in v17.FX}, index=months)
    rates[["AUD", "NZD", "NOK"]] = 5.0
    rates[["JPY", "CHF", "EUR"]] = -1.0
    s = v17.carry_returns(fx, rates, cost=0)
    assert len(s) == 3
    assert np.allclose(s.values, 0.1 / 3 + 6 / 100 / 12)


def test_newey_west_recovers_alpha():
    rng = np.random.default_rng(1)
    x = rng.normal(0, 0.04, 400)
    y = 0.005 + 0.6 * x + rng.normal(0, 0.005, 400)
    a, b, t, p = v17.newey_west_alpha(y, x)
    assert abs(a - 0.005) < 0.001 and abs(b - 0.6) < 0.03 and p < 0.001


def test_holm():
    assert v17.holm({"H1": 0.01, "H2": 0.02, "H3": 0.5}) == {"H1": True, "H2": True, "H3": False}
