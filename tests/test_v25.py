import numpy as np
import pandas as pd

from bzd import v25


def fx():
    days = pd.date_range("2026-11-01", "2026-11-30", freq="D", tz="UTC")
    return {"CAD": pd.DataFrame({"close": 1.40, "low": 1.39, "high": 1.41}, index=days)}


def test_a_sweep_below_the_order_fills_it_and_the_order_rests_an_hour():
    p = {"alt": "USDCAD", "base": "USD", "quote": "CAD", "kind": "fiat"}
    day = pd.Timestamp("2026-11-21", tz="UTC")
    t0 = day.timestamp()
    tr = np.array([[t0 + 10, 1.30, 500.0],    # 7% below fair 1.40: under the 5% order (1.33)
                   [t0 + 20, 1.32, 2000.0],   # also below: same minute, more volume
                   [t0 + 120, 1.20, 5000.0],  # two minutes later: the order is still away (60 minutes)
                   [t0 + 3700, 1.335, 50.0],  # back in the book, but 1.335 is not strictly below 1.33
                   [t0 + 3800, 1.25, 10.0]])  # filled for 10 only
    f = v25.simulate(p, day, tr, fx(), .05)
    assert [x["minute"] for x in f] == [int(t0 // 60), int((t0 + 3800) // 60)]
    first = f[0]
    assert abs(first["usd"] - 1000 * .95) < 1e-6  # 1000 USD at the order price of 1.33 CAD, paid in CAD worth 1/1.40
    assert abs(first["net"] - (1 / .95 - 1 - v25.COSTS)) < 1e-9
    assert f[1]["usd"] < 10


def test_the_screen_and_the_rule_are_frozen_in_the_preregistration():
    assert v25.sha(v25.CONFIG) in v25.DOC.read_text()


def test_forward_paper_fill_waits_for_the_next_minute_fair(monkeypatch, tmp_path):
    monkeypatch.setattr(v25, "cache", lambda: tmp_path)
    monkeypatch.setattr(v25, "universe", lambda: [{"alt": "XBTCAD", "base": "XBT", "quote": "CAD", "kind": "coin"}])
    fw = v25.Forward()
    fw.fx = {"CAD": 1.40}
    fw.fair = {100: {"XBT": 50000.0}}
    p = fw.pairs[0]
    order = 50000 * 1.40 * .95
    a = np.array([[101 * 60 + 5, order - 100, .01], [101 * 60 + 9, order + 10, 5.0]])
    fw.orders(p, a, .05)
    assert len(fw.pending) == 1 and abs(fw.pending[0]["qty"] - .01) < 1e-12
    fw.resolve(102)
    assert len(fw.pending) == 1  # no fair two minutes later yet
    fw.fair[103] = {"XBT": 50500.0}
    fw.resolve(103)
    rows = (tmp_path / "futuro" / "esecuzioni.jsonl").read_text().splitlines()
    assert len(rows) == 1 and not fw.pending
