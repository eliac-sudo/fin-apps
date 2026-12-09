import unittest

import pandas as pd

from bzd import v15 as V


class Simulate(unittest.TestCase):
    def setUp(self):
        self.days = pd.date_range("2024-01-08", periods=10, freq="D", tz="UTC")
        self.tb = pd.Series(0.05, index=self.days)

    def settlements(self, rate):
        idx = pd.date_range("2023-12-25", "2024-01-20", freq="8h", tz="UTC")
        return pd.Series(rate, index=idx)

    def test_high_funding_stays_open_and_collects_it(self):
        f = self.settlements(0.0003)                # about 33% a year
        d, sw = V.simulate(f, self.days, self.tb)
        self.assertTrue(d["open"].all())
        self.assertEqual(sw, 1)                    # the first opening
        self.assertAlmostEqual(d["filtered"].iloc[1], 3 * 0.0003 / V.LEV)

    def test_low_funding_stays_flat_at_the_tbill(self):
        f = self.settlements(0.00001)
        d, sw = V.simulate(f, self.days, self.tb)
        self.assertFalse(d["open"].any())
        self.assertEqual(sw, 0)
        self.assertAlmostEqual(d["filtered"].iloc[0], 0.05 / 365)

    def test_decision_ignores_the_day_ahead(self):
        f = self.settlements(0.00001)
        f[f.index > self.days[0]] = 0.001         # funding jumps right after the first decision
        d, _ = V.simulate(f, self.days[:1], self.tb[:1])
        self.assertFalse(d["open"].iloc[0])


class Frozen(unittest.TestCase):
    def test_config_hash_is_in_the_preregistration(self):
        self.assertIn(V.config_hash(), V.DOC.read_text())

    def test_judgement_waits(self):
        if pd.Timestamp.now(tz="UTC") < pd.Timestamp("2027-06-10", tz="UTC"):
            with self.assertRaises(SystemExit):
                V.giudizio(confirm=True)


if __name__ == "__main__":
    unittest.main()
