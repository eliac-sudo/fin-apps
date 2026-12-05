import json, os, tempfile, unittest
from datetime import datetime, timezone
from unittest import mock

from bzd import classifiche as C

NOW = datetime(2026, 12, 5, 12, tzinfo=timezone.utc)
JAN1 = int(datetime(2026, 1, 1, tzinfo=timezone.utc).timestamp() * 1000)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        env = mock.patch.dict(os.environ, {"BZD_DATA": self.tmp.name})
        env.start()
        self.addCleanup(env.stop)


class TestRankings(Base):
    def test_stocks_keep_large_common_shares_and_rank_by_ytd(self):
        rows = [{"symbol": "AAA", "name": "Alpha Common Stock", "marketCap": "5000000000", "sector": "Tech"},
                {"symbol": "BBB", "name": "Beta", "marketCap": "3000000000", "sector": "Energy"},
                {"symbol": "SML", "name": "Small", "marketCap": "100000000"},
                {"symbol": "WWW", "name": "W Warrant", "marketCap": "9000000000"}]
        with mock.patch.object(C, "get", return_value={"data": {"rows": rows}}), \
             mock.patch.object(C, "spark", return_value={"AAA": (10, 12, 11), "BBB": (10, 30, 20)}):
            r = C.stocks(log=lambda *a, **k: None)
        self.assertEqual([x["symbol"] for x in r["top"]], ["BBB", "AAA"])
        self.assertEqual(r["universe"], 2)
        self.assertAlmostEqual(r["top"][0]["ytd"], 200)
        self.assertEqual(r["top"][1]["name"], "Alpha")

    def test_year_open_rejects_a_different_token_with_the_same_ticker(self):
        same = [[JAN1, "1.0", "", "", "1.0"], [JAN1 + 86400000, "1.5", "", "", "2.0"]]
        with mock.patch.object(C, "get", return_value=same):
            self.assertEqual(C.year_open("XYZ", JAN1, 2.05), 1.0)
            self.assertIsNone(C.year_open("XYZ", JAN1, 50.0))  # Binance's XYZ trades at 2, CoinGecko's at 50: not the same coin

    def test_crypto_leaves_out_stablecoins(self):
        coins = [{"symbol": "usdt", "name": "Tether", "current_price": 1.0}, {"symbol": "abc", "name": "Abc", "current_price": 2.0, "market_cap": 1, "market_cap_rank": 9}]
        def fake(url, timeout=60):
            return coins if "coingecko" in url else [[JAN1, "1.0", "", "", "2.0"]]
        with mock.patch.object(C, "get", side_effect=fake), mock.patch.object(C.time, "sleep"):
            r = C.crypto(NOW, log=lambda *a, **k: None)
        self.assertEqual([x["symbol"] for x in r["top"]], ["ABC"])
        self.assertAlmostEqual(r["top"][0]["ytd"], 100)


class TestOnchain(Base):
    def test_dominance_splits_btc_eth_stable_and_others_and_keeps_history(self):
        g = {"data": {"total_market_cap": {"usd": 2e12}, "total_volume": {"usd": 1e11}, "market_cap_change_percentage_24h_usd": -2,
                      "market_cap_percentage": {"btc": 55, "eth": 10, "usdt": 6, "usdc": 2, "xrp": 3}}}
        with mock.patch.object(C, "get", return_value=g):
            r = C.dominance(NOW)
        self.assertEqual((r["btc"], r["eth"], r["stable"], r["others"]), (55, 10, 8, 27))
        self.assertTrue((C.store() / "dominance.jsonl").exists())

    def test_a_failing_source_keeps_the_last_good_value(self):
        (C.store() / "latest.json").write_text(json.dumps({"bitcoin": {"hashrate_eh": 900}}))
        ok = lambda *a, **k: {"x": 1}
        with mock.patch.multiple(C, stocks=ok, crypto=ok, others=ok, dominance=ok, defi=ok, overview=ok, stables=ok, yields=ok,
                                 bitcoin=mock.Mock(side_effect=OSError("down"))):
            out = C.collect(NOW, log=lambda *a, **k: None)
        self.assertEqual(out["bitcoin"], {"hashrate_eh": 900})
        self.assertIn("tengo il dato precedente", out["errors"]["bitcoin"])


if __name__ == "__main__":
    unittest.main()
