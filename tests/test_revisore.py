"""Level 1 of the statistical reviewer: multiple testing over the programme, t > 3, minimum Bayes factor, p recomputed from t."""
import json

import numpy as np
import pytest
from scipy import stats

from bzd import revisore as R

# Harvey, Liu and Zhu (2016), Table 4: ten tests, p-values in percent; Bonferroni finds 3, Holm 4 at 5%
HLZ_P = [4.66, 0.85, 2.71, 0.05, 3.00, 0.84, 0.001, 0.001, 0.60, 1.28]


def test_holm_reproduces_hlz_table4():
    ps = [p / 100 for p in HLZ_P]
    assert sum(R.holm(ps)) == 4
    assert sum(p <= 0.05 / len(ps) for p in ps) == 3  # Bonferroni, same table


def test_bhy_matches_scipy():
    rng = np.random.default_rng(1)
    ps = list(np.concatenate([rng.uniform(0, 1, 80), rng.uniform(0, 1e-4, 20)]))
    for alpha in (0.01, 0.05):
        ours = R.bhy(ps, alpha)
        ref = stats.false_discovery_control(ps, method="by") <= alpha
        assert ours == list(ref)


def test_mbf_and_null_probability():
    assert R.mbf(2.0) == pytest.approx(0.135, abs=1e-3)  # Harvey (2017): 0.14
    assert R.null_probability(R.mbf(2.6), 1) == pytest.approx(0.033, abs=1e-3)  # Harvey (2017): "a 0.033 chance"


def test_statcheck():
    t, n = 2.5, 40
    good = {"p": float(stats.t(n - 1).sf(t)), "t": t, "n": n, "p_source": "file"}
    assert R.statcheck(good) == "ok"
    assert R.statcheck({**good, "p": 2 * good["p"]}) == "ok"  # two-sided is accepted
    assert R.statcheck({**good, "p": 0.2}) == "non torna"
    assert R.statcheck({**good, "n": None}) is None
    assert R.statcheck({**good, "p_source": "ricalcolato da t"}) is None


def _write(tmp_path, name, d):
    (tmp_path / name).write_text(json.dumps(d))


def test_collect_and_judge(tmp_path):
    _write(tmp_path, "validation_v1_storico.json", {"results": {
        "A": {"p": 1e-6, "t": 5.2, "months": 60, "outcome": "supportata", "by_year": {"2021": {"p": 0.5}}},
        "B": {"p": 0.004, "t": 2.75, "months": 60, "outcome": "supportata"},
        "C": {"p": 0.6, "t": -0.25, "months": 60, "outcome": "non supportata"},
        "descriptive": {"D": {"p": 0.01, "t": 2.4, "n": 30}}}})
    _write(tmp_path, "validation_v2_storico.json", {"verdict": {"H1": True}, "results": {"x": {"pnl": 1}}})
    rows = R.review(R.collect(tmp_path))
    by = {r["id"]: r for r in rows}
    assert set(by) == {"v1/results/A", "v1/results/B", "v1/results/C", "v1/results/descriptive/D", "v2/H1"}
    assert by["v1/results/descriptive/D"]["kind"] == "descrittiva"
    assert by["v1/results/A"]["review"] == "regge"
    assert by["v1/results/B"]["review"] in ("con riserva", "non più", "regge, con note")
    assert any("sotto la soglia 3" in x for x in by["v1/results/B"]["reasons"])
    assert by["v1/results/C"]["review"] == "non reggeva"
    assert by["v2/H1"]["review"] == "non controllabile"


def test_families_count_as_one():
    assert R.family("v22/H1") == R.family("v19/main") == "short sulle nuove quotazioni"
    assert R.family("v14/results/H1") == "v14"


def test_real_register_is_consistent():
    rows = R.review(R.collect())
    s = R.summary(rows)
    assert s["confirmatory"] > 90 and s["held"] > 10
    assert s["statcheck_bad"] == []  # every saved p agrees with its t and sample size
