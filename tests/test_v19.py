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
