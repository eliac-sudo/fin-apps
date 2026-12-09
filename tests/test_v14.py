import unittest

import numpy as np
import pandas as pd

from bzd import v14 as V


class Holm(unittest.TestCase):
    def test_second_hypothesis_needs_the_first(self):
        r = V.holm({"H1": {"events": 50, "p": 0.04}, "H2": {"events": 50, "p": 0.001}}, 0.05, 30)
        self.assertEqual(r["H2"]["outcome"], "supportata")
        self.assertEqual(r["H1"]["outcome"], "supportata")
        r = V.holm({"H1": {"events": 50, "p": 0.04}, "H2": {"events": 50, "p": 0.03}}, 0.05, 30)
        self.assertEqual(r["H2"]["outcome"], "non supportata")
        self.assertEqual(r["H1"]["outcome"], "non supportata")

    def test_too_few_events(self):
        r = V.holm({"H1": {"events": 10, "p": 0.001}}, 0.05, 30)
        self.assertEqual(r["H1"]["outcome"], "non informativa")


class OneSided(unittest.TestCase):
    def test_positive_mean_gives_small_p(self):
        t, p = V.one_sided(np.r_[np.full(20, 0.01), np.full(20, 0.012)])
        self.assertGreater(t, 0)
        self.assertLess(p, 0.01)


class Frozen(unittest.TestCase):
    def test_config_hash_is_in_the_preregistration(self):
        self.assertIn(V.config_hash(), V.DOC.read_text())

    def test_run_refuses_a_second_time(self):
        if V.RESULTS.exists():
            with self.assertRaises(SystemExit):
                V.run(confirm=True)


if __name__ == "__main__":
    unittest.main()
