import json
from datetime import date

from bzd import arbmulti as A


def test_canon_coins_aliases_stocks_and_lookalikes():
    assert A.canon("XBT") == "BTC" and A.canon("btc") == "BTC" and A.canon("MATIC") == "POL"
    assert A.canon("AAPLX") == "AAPL·x" and A.canon("AAPLx") == "AAPL·x" and A.canon("TSLAON") == "TSLA·on"
    assert A.canon("ELON") is None and A.canon("MON") is None and A.canon("BOX") is None and A.canon(None) is None
    assert A.split("BTCUSDT") == ("BTC", "USDT") and A.split("ETHBTC") == (None, None)


def test_row_drops_bad_books():
    assert A.row("BTC", "USDT", "100", "101", "1", "1")[4] == 100.0
    assert A.row("BTC", "EUR", "100", "101") is None  # quote not followed
    assert A.row("BTC", "USDT", "0", "101") is None and A.row("BTC", "USDT", "100", "40") is None


def test_usd_books_converts_and_filters_thin_and_wide():
    raw = {"binance": [("BTC", "USDT", 100.0, 100.1, 5000.0, None), ("ETH", "USDT", 10.0, 10.01, 10.0, 1000.0)],  # ETH too thin
           "upbit": [("BTC", "KRW", 140000.0, 140100.0, 5_000_000.0, None)],
           "htx": [("BTC", "USDT", 90.0, 99.0, 5000.0, None)]}  # 10% spread: stale
    wide = []
    b = A.usd_books(raw, {"USDT": 0.999}, 1400.0, wide)
    assert set(b) == {"BTC"} and abs(b["BTC"]["binance"][0] - 99.9) < 1e-9 and abs(b["BTC"]["upbit"][0] - 100.0) < 1e-9
    assert "htx" not in b["BTC"] and wide[0]["venue"] == "htx"


def test_gaps_after_fees_korea_apart_and_outliers_out():
    books = {"BTC": {"binance": (100.0, 100.01), "kraken": (102.0, 102.1), "okx": (100.0, 100.02), "upbit": (110.0, 110.1), "gate": (300.0, 300.1)}}
    rows, odd = A.gaps(books)
    r = rows[0]
    assert r["buy"] == "binance" and r["sell"] == "kraken" and r["kind"] == "cex"
    assert abs(r["net"] - (102.0 * (1 - .004) / (100.01 * 1.001) - 1)) < 1e-4
    assert odd == [{"asset": "BTC", "venue": "gate", "off": round(300.05 / 100.5 - 1, 4)}] or odd[0]["venue"] == "gate"
    k = A.korea(books)
    assert k[0]["asset"] == "BTC" and k[0]["premium"] > .05


def test_tokens_against_the_real_thing():
    books = {"AAPL·x": {"bybit": (101.0, 101.2), "kraken": (100.8, 101.0)}, "PAXG": {"binance": (3680.0, 3681.0)}}
    ref = {"stocks": {"AAPL": (100.0, True)}, "gold": 3700.0}
    t = {r["asset"]: r for r in A.tokens(books, ref)}
    assert abs(t["AAPL·x"]["premium"] - .010) < 1e-3 and t["AAPL·x"]["open"] and t["AAPL·x"]["kind"] == "xStocks"
    assert t["PAXG"]["premium"] < 0


def test_step_alerts_only_when_held_and_once(tmp_path, monkeypatch):
    monkeypatch.setenv("BZD_DATA", str(tmp_path))
    A._STATE.update(prev=set(), sent={}, since={})
    gap = {"asset": "ETH", "buy": "mexc", "sell": "kraken", "net": .02, "venues": 5, "kind": "cex", "spread": .02}
    monkeypatch.setattr(A, "read_all", lambda now=None: {"at": "2026-12-16T10:00:00+00:00", "gaps": [dict(gap)], "odd": [], "korea": [], "tokens": [],
                                                       "wide": [], "venues": {}, "errors": {}, "stable": {}, "dex_age": None})
    sent = []
    A.step(now=1000, send=sent.append)
    assert sent == []  # first read: not held yet
    A.step(now=1060, send=sent.append)
    assert len(sent) == 1 and "ETH" in A.text(sent[0]) and "MEXC" in A.text(sent[0])
    A.step(now=1120, send=sent.append)
    assert len(sent) == 1  # cooldown
    last = json.loads((tmp_path / "arbitraggio" / "multi" / "ultimo.json").read_text())
    assert last["gaps"][0]["since"] == "2026-12-16T10:00:00+00:00"


def test_riepilogo_counts_episodes(tmp_path):
    lines = []
    for m in (0, 1, 2, 10, 11):  # two episodes: 3 minutes, then 2
        lines.append(json.dumps({"at": f"2026-12-16T10:{m:02d}:00+00:00", "gaps": [{"asset": "SOL", "buy": "gate", "sell": "okx", "net": .012, "kind": "cex"}]}))
    (tmp_path / "2026-12-16.jsonl").write_text("\n".join(lines))
    r = A.riepilogo(root=tmp_path, today=date(2026, 12, 16))
    assert r[0]["episodes"] == 2 and r[0]["minutes"] == 5 and r[0]["longest_min"] == 3 and r[0]["best"] == .012
