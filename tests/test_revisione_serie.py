"""Step two of the reviewer: block length, stationary bootstrap, Newey-West, PSR/DSR on known cases."""
import numpy as np
import pytest
from scipy import stats

from bzd import revisione_serie as S


def ar1(phi, n, seed=0):
    rng = np.random.default_rng(seed)
    e = rng.normal(size=n)
    x = np.zeros(n)
    for i in range(1, n):
        x[i] = phi * x[i - 1] + e[i]
    return x


def test_block_length_grows_with_dependence():
    iid, dep = S.optimal_block(ar1(0.0, 500)), S.optimal_block(ar1(0.8, 500))
    assert iid < 3 < dep
    assert S.optimal_block([1.0] * 5) == 1.0  # too short: no blocks


def test_stationary_indices_wrap_and_cover():
    idx = S.stationary_indices(50, 5, np.random.default_rng(1))
    assert idx.min() >= 0 and idx.max() < 50 and len(idx) == 50


def test_bootstrap_p():
    rng = np.random.default_rng(2)
    assert S.bootstrap_p(rng.normal(0.5, 1, 200), 2, reps=2000) < 0.01
    assert 0.2 < S.bootstrap_p(rng.normal(0.0, 1, 200), 2, reps=2000) < 0.8


def test_newey_west_without_lags_is_the_plain_t():
    x = np.random.default_rng(3).normal(0.2, 1, 300)
    t_nw, _ = S.newey_west_t(x, lags=0)
    n = len(x)
    assert t_nw == pytest.approx(stats.ttest_1samp(x, 0).statistic * np.sqrt(n / (n - 1)), rel=1e-9)
    assert abs(S.newey_west_t(ar1(0.6, 400) + 0.1)[0]) < abs(stats.ttest_1samp(ar1(0.6, 400) + 0.1, 0).statistic)


def test_psr_and_dsr_reproduce_bailey_lopez_de_prado():
    sr = 2.5 / 250 ** 0.5
    assert S.psr(sr, S.exp_max_sr(0.5 / 250, 100), 1250, -3, 10) == pytest.approx(0.9004, abs=1e-4)
    assert S.min_trl(2 / 12 ** 0.5, 1 / 12 ** 0.5, -0.72, 5.78) == pytest.approx(59.895, abs=1e-3)


def test_robust_and_verdict():
    x = np.random.default_rng(4).normal(0.03, 0.05, 60)
    r = S.robust(x, {"a": 100, "b": 180}, events=np.random.default_rng(5).normal(0.03, 0.1, 400))
    assert set(r["dsr"]) == {"a", "b"} and r["mean_without_best10"] < r["mean_event"]
    review, notes = S.verdict(r, r["t"])
    assert review in ("regge", "con riserva", "non più")
    assert S.verdict(r, r["t"] + 1)[0] == "serie diversa"
