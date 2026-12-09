import unittest

import numpy as np
import pandas as pd

from bzd import v12 as V

CFG = V.load_config()


class CrashDays(unittest.TestCase):
    def test_only_a_drop_beyond_three_sigma_counts(self):
        rng = np.random.default_rng(0)
        r = rng.normal(0, 0.01, 60)
        r[40], r[50] = -0.2, 0.2   # a crash and a jump of the same size
        d = pd.DataFrame({"close": 100 * np.exp(np.cumsum(r))}, index=pd.date_range("2024-01-01", periods=60, tz="UTC"))
        hits = list(np.where(V.crash_days(d, CFG).values)[0])
        self.assertIn(40, hits)
        self.assertNotIn(50, hits)

    def test_sigma_ignores_the_day_itself(self):
        r = np.r_[np.full(35, 0.0), [-0.05]] + np.r_[np.tile([0.01, -0.01], 18)[:35], [0]]
        d = pd.DataFrame({"close": 100 * np.exp(np.cumsum(r))}, index=pd.date_range("2024-01-01", periods=36, tz="UTC"))
        self.assertTrue(V.crash_days(d, CFG).iloc[-1])


class Frozen(unittest.TestCase):
    def test_config_hash_is_in_the_preregistration(self):
        self.assertIn(V.config_hash(), V.DOC.read_text())

    def test_run_refuses_a_second_time(self):
        if V.RESULTS.exists():
            with self.assertRaises(SystemExit):
                V.run(confirm=True)


if __name__ == "__main__":
    unittest.main()
