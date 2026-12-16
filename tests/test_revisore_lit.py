"""The literature behind the reviewer: quotes must be found in the text, metadata must be complete, and the papers' own worked examples
must come out of the formulas the reviewer will use (Bailey and López de Prado 2012 and 2014, Harvey 2017)."""
import json, math

import pytest
from scipy.stats import norm

from bzd import revisore_lit as L

EMC = 0.5772156649  # Euler-Mascheroni, as in Bailey and López de Prado (2014), Snippet 1


def psr(sr, ref, t, skew, kurt):  # Bailey and López de Prado (2012), appendix code
    return norm.cdf((sr - ref) * (t - 1) ** 0.5 / (1 - sr * skew + sr ** 2 * (kurt - 1) / 4) ** 0.5)


def min_trl(sr, ref, skew, kurt, prob):
    return 1 + (1 - skew * sr + (kurt - 1) / 4 * sr ** 2) * (norm.ppf(prob) / (sr - ref)) ** 2


def exp_max_sr(var, n):  # Bailey and López de Prado (2014), getExpMaxSR with mu=0
    return var ** 0.5 * ((1 - EMC) * norm.ppf(1 - 1 / n) + EMC * norm.ppf(1 - 1 / (n * math.e)))


def test_squash_ignores_pdf_breaks():
    assert L.squash("out-of- sample") == L.squash("out-of-sample")
    assert L.squash("signiﬁcance") == L.squash("significance")


def test_check_finds_real_and_rejects_invented(tmp_path):
    (tmp_path / "a.txt").write_text("We choose to set αw at 5% (Holm, FWER)\nand αd at 1% (BHY, FDR) for our main re-\nsults.")
    works = [{"key": "a", "quotes": [{"text": "We choose to set αw at 5% (Holm, FWER) and αd at 1% (BHY, FDR) for our main results.", "use": ""},
                                      {"text": "A t-statistic of 2 is enough.", "use": ""}]},
             {"key": "missing", "quotes": [{"text": "anything", "use": ""}]}]
    bad = L.check(works, tmp_path)
    assert [(k, why) for k, _, why in bad] == [("a", "citazione non trovata"), ("missing", "testo mancante")]


def test_config_complete():
    works = L.load()
    assert len(works) == len({w["key"] for w in works})
    for w in works:
        assert w["title"] and w["authors"] and w["year"] and w["venue"], w["key"]
        assert w["doi"] or w.get("arxiv") or w.get("openalex"), w["key"]
        assert w["read"] in ("testo completo", "abstract", "solo scheda")
        if w["read"] != "testo completo":
            assert not w["quotes"], f"{w['key']}: no quotes from a paper we didn't read in full"


@pytest.mark.skipif(not L.TEXTS.exists(), reason="the texts live on the server only")
def test_every_quote_is_in_its_text():
    assert L.check() == []


def test_psr_and_min_trl_reproduce_the_paper():
    # Bailey and López de Prado (2012), appendix A.3: monthly SR 2/sqrt(12), skew -0.72, kurtosis 5.78, reference 1/sqrt(12)
    sr, ref = 2 / 12 ** 0.5, 1 / 12 ** 0.5
    assert min_trl(sr, ref, -0.72, 5.78, 0.95) == pytest.approx(59.895, abs=1e-3)
    assert psr(sr, ref, 59.895, -0.72, 5.78) == pytest.approx(0.95, abs=1e-6)


def test_deflated_sharpe_reproduces_the_paper():
    # Bailey and López de Prado (2014), numerical example: annual SR 2.5, variance of trials' SR 0.5, T=1250 days, skew -3, kurtosis 10.
    # The paper: "only a 90% chance" with N=100 trials; with N=46 the discovery would have passed at 95%.
    sr = 2.5 / 250 ** 0.5
    assert psr(sr, exp_max_sr(0.5 / 250, 100), 1250, -3, 10) == pytest.approx(0.9004, abs=1e-4)
    assert psr(sr, exp_max_sr(0.5 / 250, 46), 1250, -3, 10) == pytest.approx(0.95, abs=1e-3)


def test_minimum_bayes_factor_reproduces_harvey():
    # Harvey (2017): Z=2 gives an MBF of 0.14; t=2.6 gives 0.034
    assert math.exp(-2 ** 2 / 2) == pytest.approx(0.14, abs=0.005)
    assert math.exp(-2.6 ** 2 / 2) == pytest.approx(0.034, abs=0.0005)


def test_cscv_combinations_reproduce_the_paper():
    # Bailey et al. (2017) write "if S = 16, we will form 12, 780 combinations"; C(16,8) is 12,870: a typo in the paper.
    assert math.comb(16, 8) == 12870
