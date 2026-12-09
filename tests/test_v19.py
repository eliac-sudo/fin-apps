import pandas as pd

from bzd import v19


def test_event_short_hedged(monkeypatch):
    monkeypatch.setattr(v19, "funding", lambda coin, s, e: 0.01 if coin != "BTC" else 0.002)
    days = pd.date_range("2025-03-01", periods=40, freq="D", tz="UTC")
    coin = pd.Series([10.0] * 2 + [10.0 * (1 - 0.01 * i) for i in range(38)], index=days)  # falls 1% a day after entry
    btc = pd.Series(100.0, index=pd.date_range("2025-01-01", periods=120, freq="D", tz="UTC"))
    e = v19.event("NEW", coin, btc)
    assert e["days"] == 30 and abs(e["coin_move"] + 0.30) < 1e-9
    assert abs(e["total"] - (0.30 + 0.01 - 0.002 - v19.COST)) < 1e-9


def test_event_outside_window_and_short_history():
    days = pd.date_range("2023-06-01", periods=40, freq="D", tz="UTC")
    btc = pd.Series(1.0, index=pd.date_range("2023-01-01", periods=400, freq="D", tz="UTC"))
    assert v19.event("OLD", pd.Series(1.0, index=days), btc) is None
    short = pd.Series(1.0, index=pd.date_range("2025-03-01", periods=5, freq="D", tz="UTC"))
    assert v19.event("NEW", short, btc) is None


def test_loss_capped_at_capital(monkeypatch):
    monkeypatch.setattr(v19, "funding", lambda coin, s, e: 0.0)
    days = pd.date_range("2025-03-01", periods=40, freq="D", tz="UTC")
    coin = pd.Series([1.0] * 2 + [1.0 * 1.2 ** i for i in range(38)], index=days)
    btc = pd.Series(1.0, index=pd.date_range("2025-01-01", periods=120, freq="D", tz="UTC"))
    assert v19.event("PUMP", coin, btc)["total"] == -1.0


def test_forward_frozen_and_counts():
    v19.check_frozen_fwd()
    now = pd.Timestamp("2027-03-01", tz="UTC")
    o = lambda start: pd.Series(1.0, index=pd.date_range(start, periods=10, freq="D", tz="UTC"))
    c = v19.fwd_counts([("A", o("2026-12-20")), ("B", o("2026-12-28")), ("C", o("2027-02-10"))], now)
    assert c == {"listings": 3, "completed": 2, "months": 1}


def test_recorded_names(tmp_path):
    import gzip, json
    for day, names in (("2026-12-01", ["OLD"]), ("2026-12-11", ["BTC", "NEW"])):
        (tmp_path / day).mkdir()
        (tmp_path / day / "000000Z.json.gz").write_bytes(gzip.compress(json.dumps([{"universe": [{"name": n} for n in names]}, []]).encode()))
    assert v19.recorded_names(tmp_path) == {"BTC", "NEW"}


def test_stato_before_start_shows_no_returns():
    s = v19.stato(pd.Timestamp("2026-12-09", tz="UTC"))
    assert s["listings"] == 0 and not any(k in s for k in ("mean", "total", "p"))
