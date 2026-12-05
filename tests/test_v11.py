import unittest

import numpy as np
import pandas as pd

from bzd import congress as Q
from bzd import v11 as V

CFG = V.load_config()

NEW = """PERIODIC TRANSACTION REPORT
Name: Hon. Richard W. Allen
ID Owner Asset Transaction
Type
Date Notification
Date
Amount Cap.
Gains >
$200?
SP Albemarle Corporation (ALB) [ST] S 12/21/2023 01/08/2024 $1,001 - $15,000
F      S     : New
SP Charles Schwab Corporation (SCHW)
[ST]
P 12/14/2023 01/08/2024 $50,001 -
$100,000
F      S     : New
NVIDIA Corporation - Common Stock (NVDA) [OP] P 11/22/2024 11/22/2024 $1,000,001 - $5,000,000
F      S     : New
D          : Purchased 50 call options with a strike price of $80 and an expiration date of 12/19/25.
US Treasury Bill 912797GD3 [GS] S 01/11/2024 02/05/2024 $15,001 - $50,000
"""
OLD = """owner asset transaction type
Date
notification Date
amount
JT
Dunkin' Brands group, Inc.  (DNKN)s 05/22/2014 05/22/2014 $1,001 - $15,000 F
ILINg  s TaTus : New JT
gigamon Inc. (gIMO) P 05/22/2014 05/22/2014 $1,001 - $15,000 F
DC McDonald's Corporation (MC D)S 09/3/2014 09/3/2014 $15,001 - $50,000
"""


class TestParse(unittest.TestCase):
    def test_new_layout(self):
        rows = Q.parse(NEW)
        self.assertEqual([r["ticker"] for r in rows], ["ALB", "SCHW", "NVDA"])
        self.assertEqual(rows[1]["tx"], "P")
        self.assertEqual((rows[1]["amount_lo"], rows[1]["amount_hi"]), (50001, 100000))
        self.assertEqual(rows[1]["owner"], "SP")
        self.assertEqual(rows[2]["type"], "OP")
        self.assertIn("CALL", rows[2]["description"])

    def test_old_layout(self):
        rows = Q.parse(OLD)
        self.assertEqual([(r["ticker"], r["tx"]) for r in rows], [("DNKN", "S"), ("GIMO", "P"), ("MCD", "S")])
        self.assertEqual(rows[1]["trade_date"], "2014-05-22")
        self.assertEqual(rows[2]["owner"], "DC")


def frame(rows):
    base = {"doc_id": "2", "year": 2020, "state": "CA11", "owner": "SP", "asset": "", "type": "ST", "tx": "P", "trade_date": "2020-01-01", "notified": "2020-01-01",
            "amount_lo": 1001, "amount_hi": 15000, "description": ""}
    return pd.DataFrame([{**base, **r} for r in rows])


class TestEvents(unittest.TestCase):
    def test_purchases_keep_stocks_and_calls_only_once(self):
        df = frame([{"last": "Pelosi", "first": "Nancy", "ticker": "NVDA", "filed": "2020-03-02"},
                    {"last": "Pelosi", "first": "Nancy", "ticker": "NVDA", "filed": "2020-03-02"},
                    {"last": "Pelosi", "first": "Nancy", "ticker": "AAPL", "filed": "2020-03-02", "type": "OP", "description": "PURCHASED 20 CALL OPTIONS"},
                    {"last": "Pelosi", "first": "Nancy", "ticker": "TSLA", "filed": "2020-03-02", "type": "OP", "description": "PURCHASED PUT OPTIONS"},
                    {"last": "X", "first": "Y", "ticker": "MSFT", "filed": "2020-03-02", "tx": "S"},
                    {"last": "X", "first": "Y", "ticker": "SPY", "filed": "2020-03-02", "type": "EF"}])
        ev = V.purchases(df)
        self.assertEqual(sorted(ev.ticker), ["AAPL", "NVDA"])

    def test_entry_after_filing_and_excess_over_spy(self):
        days = pd.bdate_range("2020-01-01", periods=400)
        bench = pd.Series(100 * 1.0005 ** np.arange(400), index=days)
        up = pd.Series(100 * 1.001 ** np.arange(400), index=days)
        ev = V.purchases(frame([{"last": "A", "first": "B", "ticker": "UP", "filed": days[10].strftime("%Y-%m-%d")},
                                {"last": "A", "first": "B", "ticker": "GONE", "filed": days[10].strftime("%Y-%m-%d")}]))
        m = V.measure(ev, CFG, get=lambda t: up if t == "UP" else None, bench=bench)
        r = m[m.ticker == "UP"].iloc[0]
        self.assertEqual(r.entry, days[11].strftime("%Y-%m-%d"))
        self.assertAlmostEqual(r.x126, 1.001 ** 126 - 1.0005 ** 126 - .001, places=6)
        self.assertFalse(m[m.ticker == "GONE"].iloc[0].priced)

    def test_top_members_use_only_last_year(self):
        rows = [{"member": f"M{k}", "filed": "2019-05-01", "x_year_end": v} for k, v in enumerate([.3, .2, .1]) for _ in range(5)]
        rows += [{"member": "Late", "filed": "2020-02-01", "x_year_end": 9.0}] * 6 + [{"member": "Few", "filed": "2019-05-01", "x_year_end": 5.0}] * 4
        self.assertEqual(V.top_members(pd.DataFrame(rows), 2020, n=2), ["M0", "M1"])

    def test_leaders_by_date_and_district(self):
        L = CFG["leaders"]
        self.assertTrue(V.is_leader({"last": "Pelosi", "filed": "2020-06-01", "state": "CA12"}, L))
        self.assertFalse(V.is_leader({"last": "Pelosi", "filed": "2024-06-01", "state": "CA11"}, L))
        self.assertTrue(V.is_leader({"last": "Johnson", "filed": "2024-06-01", "state": "LA04"}, L))
        self.assertFalse(V.is_leader({"last": "Johnson", "filed": "2024-06-01", "state": "SD00"}, L))
        self.assertFalse(V.is_leader({"last": "Ryan", "filed": "2016-06-01", "state": "OH13"}, L))

    def test_holm(self):
        rows = {"H1": {"p": .001, "events": 500}, "H2": {"p": .3, "events": 100}, "H3": {"p": .01, "events": 10}}
        V.holm(rows, .05, 30)
        self.assertEqual([rows[k]["outcome"] for k in ("H1", "H2", "H3")], ["supportata", "non supportata", "non informativa"])


if __name__ == "__main__":
    unittest.main()
