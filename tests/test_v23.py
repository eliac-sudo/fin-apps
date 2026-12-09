import pandas as pd

from bzd import v23


def test_frozen():
    v23.check_frozen()


def test_coin_key():
    assert [v23.coin_key(s) for s in ("1000PEPEUSDT", "10000NEXUSDT", "1INCHUSDT", "SOLUSDT", "1000000MOGUSDT")] == ["PEPE", "NEX", "1INCH", "SOL", "MOG"]


def test_on_binance_window():
    listed = {"ABC": [pd.Timestamp("2025-01-20", tz="UTC")]}
    row = lambda day, key="ABC": pd.Series({"listed": day, "key": key})
    assert v23.on_binance(row("2025-02-15"), listed) and not v23.on_binance(row("2025-03-01"), listed) and not v23.on_binance(row("2025-01-20", "XYZ"), listed)


def test_split_and_halves():
    d = pd.DataFrame({"pump": [0.5, 0.4, 0.1, 0.0], "total": [0.3, 0.2, 0.0, -0.1]})
    a, b = v23.halves(d, "pump")
    s = v23.split(a, b)
    assert s["n_a"] == 2 and abs(s["diff"] - 0.3) < 1e-9 and s["p"] < 0.5 and not s["informative"]


def test_forward_frozen_and_stato_before_start():
    v23.check_frozen_fwd()
    assert v23.stato(pd.Timestamp("2026-12-09", tz="UTC")) == {"inizio": "2026-12-10", "listings": 0}
