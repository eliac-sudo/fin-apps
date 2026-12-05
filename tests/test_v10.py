import unittest
from unittest import mock

import numpy as np
import pandas as pd

from bzd import v10 as V

CFG = V.load_config()
T0 = pd.Timestamp("2024-03-05 00:00", tz="UTC").timestamp()


def minutes_from(closes, t0=T0, spread=0.0):
    """One-minute bars from a list of closes: open = previous close, high/low = max/min ± spread."""
    c = np.asarray(closes, float)
    o = np.r_[c[0], c[:-1]]
    t = t0 + 60 * np.arange(len(c))
    return np.c_[t, o, np.maximum(o, c) + spread, np.minimum(o, c) - spread, c, np.ones(len(c))]


def walk(n, seed=1, start=100.0, vol=0.0008):
    r = np.random.default_rng(seed).normal(0, vol, n)
    return start * np.exp(np.cumsum(r))


class Base(unittest.TestCase):
    def setUp(self):
        V._MIN.clear()
        self.addCleanup(V._MIN.clear)


class TestTrade(Base):
    def d(self, o, h, l, c, t=None):
        n = len(o)
        return {"t": np.asarray(t if t is not None else T0 + 60 * np.arange(n), float), "o": np.asarray(o, float), "h": np.asarray(h, float), "l": np.asarray(l, float), "c": np.asarray(c, float)}

    def test_target_and_stop(self):
        d = self.d([100, 100, 101], [100.5, 101, 103], [99.5, 99.8, 100.5], [100, 100.8, 102.5])
        r = V.trade(d, "EURUSDT", CFG, 1, 100, 99, 2, 1)
        self.assertEqual(r["how"], "obiettivo")
        self.assertAlmostEqual(r["gross_r"], 2)
        self.assertLess(r["net_r"], 2)

    def test_a_bar_touching_both_is_a_stop(self):
        d = self.d([100, 100], [100, 103], [100, 98], [100, 100])
        self.assertEqual(V.trade(d, "EURUSDT", CFG, 1, 100, 99, 2, 1)["how"], "stop")

    def test_a_gap_past_the_stop_exits_at_the_open(self):
        d = self.d([100, 100, 97], [100, 100.2, 97.5], [99.5, 99.6, 96], [100, 100, 97])
        r = V.trade(d, "EURUSDT", CFG, 1, 100, 99, 2, 1)
        self.assertAlmostEqual(r["gross_r"], -3)

    def test_too_close_a_stop_is_skipped(self):
        d = self.d([100, 100], [100, 101], [100, 99], [100, 100])
        self.assertIsNone(V.trade(d, "BTCUSDT", CFG, 1, 100, 99.9, 2, 1))  # 0,1% stop vs 0,1% cost

    def test_end_of_day_closes(self):
        t = [T0 + 86400 - 120, T0 + 86400 - 60, T0 + 86400]
        d = self.d([100, 100, 100], [100.2, 100.3, 100.3], [99.9, 99.9, 99.9], [100, 100.25, 100.1], t)
        r = V.trade(d, "EURUSDT", CFG, 0, 100, 99, 2, 1, V.utc_day(d["t"]))
        self.assertEqual(r["how"], "fine giornata")
        self.assertAlmostEqual(r["gross_r"], .25)


class TestStrategies(Base):
    def test_false_break_of_the_first_4h(self):
        # New York 00:00 on 5 March 2024 is 05:00 UTC. Range 100–101 for 4 hours, then a close above, then back inside.
        t0 = pd.Timestamp("2024-03-05 05:00", tz="UTC").timestamp()
        rng = list(np.tile([100.2, 100.8], 120))
        closes = rng + [101.5] * 5 + [100.5] * 30 + [99.0] * 30
        V._MIN["EURUSDT"] = minutes_from(closes, t0)
        p = {**CFG["strategies"]["S2"], "tf": "5m"}
        trades = V.s2_false_break("EURUSDT", CFG, p)
        self.assertEqual(len(trades), 1)
        self.assertEqual(trades[0]["side"], -1)

    def test_engulfing(self):
        d = {"o": np.array([101, 99.5]), "c": np.array([100, 101.5])}
        self.assertEqual(V.engulf(d, 1), 1)
        d = {"o": np.array([100, 101.5]), "c": np.array([101, 99.5])}
        self.assertEqual(V.engulf(d, 1), -1)

    def test_rejection_of_yesterdays_high(self):
        day1 = list(np.linspace(100, 102, 720)) + list(np.linspace(102, 101, 720))  # yesterday high 102, closed at 101
        day2 = [101.0] * 60 + [101.5, 102.1, 101.9, 101.7, 101.4, 101.0, 100.5] + list(np.linspace(100.5, 97, 300)) + [97] * 1073
        V._MIN["PAXGUSDT"] = minutes_from(day1 + day2, T0)
        trades = V.s6_prev_day("PAXGUSDT", CFG, CFG["strategies"]["S6"])
        self.assertTrue(trades and trades[0]["side"] == -1 and trades[0]["how"] == "obiettivo")

    def test_every_intraday_strategy_runs_on_a_random_walk(self):
        V._MIN["ETHUSDT"] = minutes_from(walk(60 * 24 * 40))
        for sid in ("S1", "S4", "S5", "S6", "S7"):
            p = CFG["strategies"][sid]
            trades = V.RUN[sid]("ETHUSDT", CFG, p)
            self.assertIsInstance(trades, list, sid)
            for t in trades:
                self.assertTrue(np.isfinite(t["net_r"]), sid)
        self.assertTrue(V.s4_engulf("ETHUSDT", CFG, CFG["strategies"]["S4"]))

    def test_rayner_on_a_fake_spy(self):
        idx = pd.date_range("1996-01-01", periods=3000, freq="B", tz="UTC")
        c = walk(3000, seed=3, vol=.012) * np.exp(np.arange(3000) * 3e-4)
        df = pd.DataFrame({"date": idx.strftime("%Y-%m-%d"), "open": np.r_[c[0], c[:-1]], "high": c, "low": c, "close": c, "volume": 1, "adjclose": c})
        with mock.patch.object(V.E, "read", return_value=df):
            trades = V.s3_rsi(CFG, CFG["strategies"]["S3"])
        self.assertTrue(trades)
        self.assertTrue(all(1 <= t["days"] <= 11 for t in trades))


class TestTest(Base):
    def test_holm(self):
        rows = {"S1": {"p": .001, "trades": 100}, "S2": {"p": .02, "trades": 100}, "S3": {"p": .5, "trades": 100}, "S4": {"p": .001, "trades": 5}}
        V.holm(rows, .05, 30)
        self.assertEqual([rows[s]["outcome"] for s in ("S1", "S2", "S3", "S4")], ["supportata", "supportata", "non supportata", "non informativa"])

    def test_it_runs_once_and_only_when_preregistered(self):
        with mock.patch.object(V, "DOC", mock.Mock(read_text=lambda: "nothing")):
            with self.assertRaises(SystemExit):
                V.run(True, log=lambda _: None)


if __name__ == "__main__":
    unittest.main()
