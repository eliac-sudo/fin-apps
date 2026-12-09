import pandas as pd
import pytest

from bzd import v24

T0 = pd.Timestamp("2024-01-01", tz="UTC")


def frame(opens, highs=None):
    idx = pd.date_range(T0, periods=len(opens), freq="D")
    return pd.DataFrame({"open": opens, "high": highs or opens}, index=idx)


def flat_btc(n=60):
    return pd.Series(100.0, index=pd.date_range(T0 - pd.Timedelta(days=5), periods=n, freq="D"))


EMPTY = pd.Series(dtype=float, index=pd.DatetimeIndex([], tz="UTC"))


def test_expiry_matches_exit_only_without_spikes():
    c = frame([10.0] * 32 + [8.0] * 6)
    r, how = v24.sim(c, flat_btc(), EMPTY, EMPTY, T0 + pd.Timedelta(days=2))
    assert how == "scadenza"
    assert r == pytest.approx(0.2 - v24.COST)
    assert r == pytest.approx(v24.exit_only(c, flat_btc(), EMPTY, EMPTY, T0 + pd.Timedelta(days=2)))


def test_spike_in_the_middle_liquidates():
    opens = [10.0] * 40
    highs = list(opens)
    highs[10] = 19.5  # +95% intraday, then back
    c = frame(opens, highs)
    entry = T0 + pd.Timedelta(days=2)
    assert v24.sim(c, flat_btc(), EMPTY, EMPTY, entry) == (-1.0, "liquidata")
    assert v24.exit_only(c, flat_btc(), EMPTY, EMPTY, entry) == pytest.approx(-v24.COST)
    r, how = v24.sim(c, flat_btc(), EMPTY, EMPTY, entry, stop=1.5)
    assert how == "stop" and r == pytest.approx(-0.5 - v24.COST - v24.SLIP)
    r, how = v24.sim(c, flat_btc(), EMPTY, EMPTY, entry, liq=v24.LIQ_HALF)
    assert how == "scadenza"


def test_gap_over_stop_fills_at_open_without_slippage():
    opens = [10.0] * 5 + [16.0] * 35
    c = frame(opens)
    r, how = v24.sim(c, flat_btc(), EMPTY, EMPTY, T0 + pd.Timedelta(days=2), stop=1.25)
    assert how == "stop" and r == pytest.approx(-0.6 - v24.COST)


def test_funding_counts_until_btc_close_after_stop():
    opens = [10.0] * 40
    highs = list(opens)
    highs[4] = 13.0
    c = frame(opens, highs)
    fc = pd.Series(0.01, index=pd.date_range(T0, periods=40, freq="D") + pd.Timedelta(hours=8))
    r, how = v24.sim(c, flat_btc(), fc, EMPTY, T0 + pd.Timedelta(days=2), stop=1.25)
    # funding on days 2, 3, 4 (after entry, up to the next open on day 5)
    assert how == "stop" and r == pytest.approx(-0.25 + 0.03 - v24.COST - v24.SLIP)


def test_one_event_has_every_variant():
    c = frame([10.0] * 45)
    e = v24.one_event("XUSDT", c, flat_btc(), EMPTY, EMPTY)
    assert e is not None and set(v24.VARIANTS) <= set(e) and e["half"] == pytest.approx(-v24.COST / 2)


def test_refuses_without_frozen_sha(tmp_path, monkeypatch):
    doc = tmp_path / "doc.md"
    doc.write_text("niente")
    monkeypatch.setattr(v24, "DOC", doc)
    with pytest.raises(SystemExit):
        v24.check_frozen()


def test_forward_refuses_before_first_look(monkeypatch, tmp_path):
    monkeypatch.setattr(v24, "fwd_results", lambda look: tmp_path / f"{look}.json")
    with pytest.raises(SystemExit, match="2027-07-10"):
        v24.giudizio(confirm=True)


def test_forward_config_frozen():
    v24.check_frozen_fwd()


def test_fwd_week_clusters_by_iso_week():
    d = pd.DataFrame({"listed": ["2026-12-14", "2026-12-15", "2026-12-21"], "s50": [0.1, 0.3, -0.1]})
    w, t, p = v24.fwd_week(d)
    assert list(w.round(3)) == [0.2, -0.1]
