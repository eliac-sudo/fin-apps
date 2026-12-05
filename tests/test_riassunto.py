import json, os, tempfile, unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

import numpy as np

from bzd import riassunto as Q
from tests.test_aisetups import SNAP, client_with

NOW = datetime(2026, 12, 7, 7, 0, tzinfo=timezone.utc)
GOOD = {"titolo": "Cripto in forte calo, il resto quasi fermo.",
        "gruppi": [{"gruppo": "cripto", "testo": "BTC scende dell'8% in una settimana, RSI a 25."}, {"gruppo": "azioni", "testo": "Ferme."},
                   {"gruppo": "credito", "testo": "Nessun movimento."}, {"gruppo": "bond", "testo": "Fermi."}, {"gruppo": "materie", "testo": "Oro fermo."}],
        "da_guardare": ["La paura è a 11."]}


def fake_series(_market, days=Q.DAYS):
    import pandas as pd
    idx = pd.date_range("2026-08-01", periods=days, freq="D")
    c = pd.Series(100 + np.cumsum(np.sin(np.arange(days) / 5)), index=idx)
    return c, c * 0 + 45


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        env = mock.patch.dict(os.environ, {"BZD_DATA": self.tmp.name, "BZD_LLM_BUDGET_USD": "5"})
        env.start()
        self.addCleanup(env.stop)


class TestContext(Base):
    def test_markets_are_tagged_and_levels_removed(self):
        data = Q.context(SNAP, NOW)
        btc = next(m for m in data["mercati"] if m["mercato"] == "BTC")
        self.assertEqual(btc["gruppo_riassunto"], "cripto")
        self.assertNotIn("supporto", btc)
        self.assertEqual(next(m for m in data["mercati"] if m["mercato"] == "Oro")["gruppo_riassunto"], "materie")

    def test_chart_rows_keep_only_known_markets(self):
        rows = Q.chart_rows(SNAP)
        self.assertEqual([r["label"] for r in rows["cripto"]], ["BTC", "ETH"])
        self.assertEqual(rows["cripto"][0]["rsi"], 24.9)
        self.assertEqual(rows["credito"], [])


class TestChecks(Base):
    def test_good_answer_passes_and_invented_numbers_fail(self):
        allowed = Q.A.allowed_numbers(Q.context(SNAP, NOW), {})
        self.assertEqual(Q.check(GOOD, allowed), [])
        bad = {**GOOD, "titolo": "BTC a 71.250"}
        self.assertIn("71.250", Q.check(bad, allowed)[0])

    def test_every_group_needs_a_text(self):
        self.assertIn("materie", Q.check({**GOOD, "gruppi": GOOD["gruppi"][:3]}, []) [-1])


class TestRun(Base):
    def test_a_round_saves_text_and_charts(self):
        client, create = client_with(GOOD)
        with mock.patch.object(Q, "series", fake_series):
            rec = Q.run(client=client, get=lambda _: SNAP, now=NOW)
        self.assertEqual(rec["status"], "ok")
        self.assertEqual(create.call_count, 1)
        self.assertEqual(set(rec["grafici"]), {"cripto", "azioni", "materie"})
        self.assertEqual(Q.runs()[-1]["titolo"], GOOD["titolo"])
        text = Q.format_telegram(rec)
        self.assertIn("RIASSUNTO", text)
        self.assertIn("BTC −8,1%", text)
        self.assertIn("La paura è a 11.", text)

    def test_a_bad_answer_is_retried_once(self):
        bad = {**GOOD, "titolo": "BTC a 71.250"}
        client, create = client_with(bad, bad)
        with mock.patch.object(Q, "draw", return_value=None):
            rec = Q.run(client=client, get=lambda _: SNAP, now=NOW)
        self.assertEqual((rec["status"], create.call_count), ("error", 2))

    def test_nothing_is_sent_when_telegram_is_off(self):
        self.assertFalse(Q.send({"status": "ok"}))


class TestCycle(Base):
    def test_every_other_monday(self):
        from datetime import date
        self.assertTrue(Q.due(date(2026, 12, 14)))
        self.assertFalse(Q.due(date(2026, 12, 21)))
        self.assertTrue(Q.due(date(2026, 12, 28)))
        self.assertTrue(Q.due(date(2027, 1, 11)))  # across the 53-week year end
        self.assertTrue(Q.due(date(2026, 12, 15)))  # a missed Monday caught up the next day

    def test_not_due_means_no_paid_call(self):
        with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "k"}), mock.patch.object(Q, "due", return_value=False), mock.patch.object(Q, "run") as run:
            self.assertEqual(Q.main(["run", "--paga"]), 0)
        run.assert_not_called()


class TestGroup(Base):
    def ev(self, who, status="member"):
        return {"chat": {"id": -100123, "type": "supergroup", "title": "Mercati"}, "from": {"id": who}, "new_chat_member": {"status": status}}

    def test_only_the_owner_can_choose_the_group(self):
        from bzd import alerts
        with mock.patch.dict(os.environ, {"TELEGRAM_CHAT_ID": "42"}), mock.patch.object(alerts, "send_text") as st:
            alerts.group_membership(self.ev(999), log=lambda _: None)
            self.assertIsNone(Q.group_chat())
            alerts.group_membership(self.ev(42), log=lambda _: None)
            self.assertEqual(Q.group_chat(), -100123)
            self.assertEqual(st.call_args[0][1], -100123)
            alerts.group_membership(self.ev(42, "left"), log=lambda _: None)
            self.assertIsNone(Q.group_chat())

    def test_the_summary_goes_only_to_the_group(self):
        from bzd import alerts
        Q.set_group({"id": -100123, "title": "Mercati"}, True)
        rec = {"status": "ok", "ts": "2026-12-14T07:00:00+00:00", "titolo": "T", "gruppi": {}, "mercati": {}, "grafici": {}}
        with mock.patch.dict(os.environ, {"TELEGRAM_CHAT_ID": "42"}), mock.patch.object(alerts, "sending_enabled", return_value=True), mock.patch.object(alerts, "send_text") as st:
            self.assertTrue(Q.send(rec))
        self.assertEqual({c[0][1] for c in st.call_args_list}, {-100123})
        with mock.patch.dict(os.environ, {"TELEGRAM_CHAT_ID": "42"}), mock.patch.object(alerts, "sending_enabled", return_value=True), mock.patch.object(alerts, "send_text") as st:
            Q.send(rec, to_group=False)  # a test goes to the owner only
        self.assertEqual({c[0][1] for c in st.call_args_list}, {"42"})


class TestDraw(unittest.TestCase):
    def test_draw_makes_a_png(self):
        png = Q.draw("cripto", [{"market": "BTC", "label": "BTC", "d7": -8.0}, {"market": "ETH", "label": "ETH", "d7": 2.0}], get=fake_series)
        self.assertTrue(png.startswith(b"\x89PNG"))

    def test_no_data_no_chart(self):
        self.assertIsNone(Q.draw("bond", [{"market": "ZN=F", "label": "10 anni"}], get=lambda _: None))


if __name__ == "__main__":
    unittest.main()
