import gzip, json

import pytest

from bzd import snapshot as S
from bzd import strategie as ST


def write_snap(root, day, hhmmss, ctx):
    folder = root / "raw" / "hl_ctx_main" / day
    folder.mkdir(parents=True, exist_ok=True)
    meta = {"universe": [{"name": n} for n in ctx]}
    (folder / f"{hhmmss}Z.json.gz").write_bytes(gzip.compress(json.dumps([meta, [ctx[n] for n in ctx]]).encode()))


def test_mean_funding_is_yearly():
    snaps = [(None, {"BTC": {"funding": "0.00001"}}), (None, {"BTC": {"funding": "0.00003"}})]
    assert ST.mean_funding(snaps, "BTC") == pytest.approx(0.00002 * 24 * 365)
    assert ST.mean_funding(snaps, "ETH") is None


def test_new_hyperliquid_names_after_the_first_day(tmp_path, monkeypatch):
    from datetime import datetime, timedelta, timezone
    monkeypatch.setattr(ST, "DATA", tmp_path)
    d0 = (datetime.now(timezone.utc) - timedelta(days=3)).date().isoformat()
    d1 = (datetime.now(timezone.utc) - timedelta(days=1)).date().isoformat()
    write_snap(tmp_path, d0, "000000", {"BTC": {"funding": "0"}})
    write_snap(tmp_path, d1, "120000", {"BTC": {"funding": "0"}, "NEW": {"funding": "0"}})
    rows, since = ST.hl_new(days=5)
    assert since == d0 and rows == [{"coin": "NEW", "exchange": "Hyperliquid", "date": d1}]


def test_every_study_has_a_family():
    fam = {i for f in S.FAMILIES for i in f["ids"]}
    missing = [x["id"] for x in S.studies_part() if x["id"] not in fam]
    assert not missing, missing


def test_forward_tests_listed_once():
    ids = [p["id"] for p in ST.PROVE]
    assert len(ids) == len(set(ids))
