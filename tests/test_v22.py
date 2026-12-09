import pandas as pd

from bzd import v22


def test_frozen():
    v22.check_frozen()


def test_event_with_binance_funding():
    days = pd.date_range("2025-03-01", periods=40, freq="D", tz="UTC")
    coin = pd.Series([10.0] * 2 + [10.0 * (1 - 0.01 * i) for i in range(38)], index=days)
    btc = pd.Series(100.0, index=pd.date_range("2025-01-01", periods=120, freq="D", tz="UTC"))
    f = pd.Series(0.001, index=pd.date_range("2025-03-01", periods=120, freq="8h", tz="UTC"))
    fb = f * 0
    e = v22.event("NEWUSDT", coin, btc, f, fb, pd.Timestamp("2025-01-01", tz="UTC"), pd.Timestamp("2025-12-31", tz="UTC"))
    assert e["days"] == 30 and abs(e["coin_move"] + 0.30) < 1e-9
    assert abs(e["funding"] - 0.090) < 1e-9  # 90 settlements in (entry, exit]
    assert abs(e["total"] - (0.30 + 0.09 - v22.COST)) < 1e-9


def test_event_outside_window():
    days = pd.date_range("2020-06-01", periods=40, freq="D", tz="UTC")
    btc = pd.Series(1.0, index=pd.date_range("2020-01-01", periods=400, freq="D", tz="UTC"))
    e = pd.Series(dtype=float)
    assert v22.event("OLD", pd.Series(1.0, index=days), btc, e, e, pd.Timestamp("2021-01-01", tz="UTC"), pd.Timestamp("2026-10-31", tz="UTC")) is None


def test_microseconds_and_months():
    assert v22.ms(1740787200000000) == 1740787200000 and v22.ms(1740787200000) == 1740787200000
    assert v22.next_months("2025-11") == ["2025-11", "2025-12", "2026-01"]


def test_missing_funding_counts_as_zero():
    days = pd.date_range("2025-03-01", periods=40, freq="D", tz="UTC")
    btc = pd.Series(1.0, index=pd.date_range("2025-01-01", periods=120, freq="D", tz="UTC"))
    none = v22.funding("NOSUCHUSDT", [])
    e = v22.event("NEWUSDT", pd.Series(1.0, index=days), btc, none, none, pd.Timestamp("2025-01-01", tz="UTC"), pd.Timestamp("2025-12-31", tz="UTC"))
    assert e["funding"] == 0.0


def test_non_ascii_symbol_url(monkeypatch, tmp_path):
    monkeypatch.setenv("BZD_DATA", str(tmp_path))
    seen = {}

    class R:
        def read(self):
            return b"ok"

    monkeypatch.setattr(v22.urllib.request, "urlopen", lambda req, timeout: seen.setdefault("url", req.full_url) and R())
    assert v22.fetch("https://x.test/a?prefix=klines/币安人生USDT/&delimiter=/", "t.xml") == b"ok"
    assert seen["url"].isascii() and "%E5%B8%81" in seen["url"]


def test_forward_frozen_and_weeks():
    v22.check_frozen_fwd()
    d = pd.DataFrame({"listed": ["2027-01-04", "2027-01-06", "2027-01-12", "2027-01-20"], "total": [0.1, 0.3, -0.1, 0.2]})
    w, t, p = v22.week_summary(d)
    assert list(w.round(3)) == [0.2, -0.1, 0.2] and p < 0.5


def test_stato_before_start():
    assert v22.stato(pd.Timestamp("2026-12-09", tz="UTC")) == {"inizio": "2026-12-10", "listings": 0}
