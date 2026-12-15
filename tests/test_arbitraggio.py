from bzd import arbitraggio as A

FX = {"CAD": (1.40, 0), "EUR": (0.92, 0), "GBP": (0.78, 0), "AUD": (1.55, 0), "CHF": (0.87, 0), "JPY": (150.0, 0)}


def kraken(**extra):
    k = {"BTC/USD": (99990.0, 100010.0), "USDT/USD": (1.0, 1.0), "USDC/USD": (1.0, 1.0), "BTC/CAD": (139900.0, 140100.0),
         "USD/CAD": (1.399, 1.401), "EUR/USD": (1.086, 1.088)}
    k.update(extra)
    return k


def test_normal_books_show_only_the_fees():
    rows = {r["pair"]: r for r in A.fiat_gaps(kraken(), FX)}
    assert set(rows) >= {"BTC/CAD", "USD/CAD", "EUR/USD"}
    for r in rows.values():
        assert A.edge(r) < 0  # nothing to take after the fee


def test_a_broken_cad_book_is_cheap():
    rows = {r["pair"]: r for r in A.fiat_gaps(kraken(**{"BTC/CAD": (60000.0, 61000.0), "USD/CAD": (0.99, 1.0)}), FX)}
    assert rows["BTC/CAD"]["cheap"] > .5 and rows["BTC/CAD"]["q_per_usd"] == 1.40
    assert rows["USD/CAD"]["cheap"] > .25  # one USD buys too few CAD: CAD is the dear side, so selling CAD for USD pays
    assert "Kraken BTC/CAD" in A.text([{**rows["BTC/CAD"], "usd_size": 12000}])


def test_cross_exchange_gap_is_net_of_both_fees():
    x = {("binance", "BTC"): (100990.0, 101000.0, "USDT"), ("okx", "BTC"): (100000.0, 100010.0, "USDT")}
    r = [r for r in A.cross_gaps(kraken(), x) if r["pair"].startswith("BTC")][0]
    assert r["buy"] == "okx" and r["sell"] == "binance"
    assert abs(r["net"] - (100990 * .999 / (100010 * 1.001) - 1)) < 1e-9


def test_a_gap_must_hold_two_reads_before_it_alerts(monkeypatch, tmp_path):
    monkeypatch.setenv("BZD_DATA", str(tmp_path))
    A._STATE.update(prev=set(), sent={})
    broken = {"at": "x", "fx": {}, "rows": A.fiat_gaps(kraken(**{"BTC/CAD": (60000.0, 61000.0)}), FX)}
    monkeypatch.setattr(A, "read_once", lambda now=None: broken)
    monkeypatch.setattr(A, "size_usd", lambda r: 1000.0)
    sent = []
    A.step(send=sent.append)
    assert sent == []
    A.step(send=sent.append)
    assert len(sent) == 1 and sent[0][0]["pair"] == "BTC/CAD"
    A.step(send=sent.append)
    assert len(sent) == 1  # cooldown
    assert (tmp_path / "arbitraggio" / "ultimo.json").exists()
