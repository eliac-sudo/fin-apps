import json, os, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest import mock

from bzd import agents as G, literature as L, research as R

ABSTRACT = "We find that retail investors buy after price declines. Returns over the next 20 days are 1.5% higher for stocks they buy. The sample covers 2010 to 2020."
PAPER = {"key": "p1", "title": "Retail Dip Buying", "year": 2021, "venue": "J", "authors_found": ["Ann"], "url": "u", "id": "W1", "source": "catalogo", "claims": []}


def note(**kw):
    return {"tesi": "Il retail compra dopo i cali.", "metodo": "Regressioni.", "dati": "Azioni dal 2010 al 2020.", "risultati": [{"punto": "Rendimenti più alti a 20 giorni", "quote": "Returns over the next 20 days are 1.5% higher"}],
            "affermazioni": [], "pertinenza": "alta", "moduli": ["chi compra"], "perche": "Misura lo stesso comportamento.", "idea": "", "limiti": [], **kw}


def client_with(*replies, stop="end_turn"):
    """A fake API client, so no test spends money."""
    def resp(r):
        return NS(stop_reason=stop, model="claude-opus-5-5", usage=NS(input_tokens=1000, output_tokens=500, cache_read_input_tokens=0, cache_creation_input_tokens=0), content=[NS(type="text", text=json.dumps(r))])
    create = mock.Mock(side_effect=[resp(r) for r in replies])
    return NS(beta=NS(messages=NS(create=create)), messages=NS(create=create)), create


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        env = mock.patch.dict(os.environ, {"BZD_DATA": self.tmp.name, "BZD_LLM_BUDGET_USD": "5"})
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop("BZD_MODEL", None)


class TestReport(unittest.TestCase):
    def test_every_claim_is_copied_word_for_word_from_the_report(self):
        text = R.norm(R.report_text())
        self.assertTrue(text)
        self.assertEqual([r["key"] for r in R.GEMINI_REFS for c in r["claims"] if R.norm(c) not in text], [])
        self.assertEqual([c for c in R.UNSOURCED if R.norm(c) not in text], [])


class TestVerify(unittest.TestCase):
    def work(self, title="Investor Sentiment and the Cross-Section of Stock Returns", year=2006, venue="The Journal of Finance", author="Malcolm Baker"):
        return {"id": "W1", "doi": "d", "title": title, "publication_year": year, "cited_by_count": 9, "authorships": [{"author": {"display_name": author}}], "primary_location": {"source": {"display_name": venue}}}

    REF = {"key": "bw", "authors": "Baker, Wurgler", "year": 2006, "venue": "Journal of Finance", "title": "Investor Sentiment and the Cross-Section of Stock Returns", "claims": []}

    def test_a_full_match_is_confirmed(self):
        self.assertEqual(R.verify(self.REF, lambda q: [self.work()])["esito"], "confermato")

    def test_another_year_is_flagged_not_rejected(self):
        self.assertEqual(R.verify(self.REF, lambda q: [self.work(year=2004)])["esito"], "esiste, dettagli diversi")

    def test_same_title_by_someone_else_is_not_the_paper(self):
        self.assertEqual(R.verify(self.REF, lambda q: [self.work(author="Jane Doe")])["esito"], "non trovato")

    def test_the_best_of_several_results_wins(self):
        r = R.verify(self.REF, lambda q: [self.work(title="Something else"), self.work()])
        self.assertEqual((r["esito"], r["match"]["title"]), ("confermato", self.REF["title"]))

    def test_abstracts_are_rebuilt_in_order(self):
        self.assertEqual(R.from_inverted({"world": [1], "hello": [0], "again": [2]}), "hello world again")
        self.assertEqual(R.from_inverted(None), "")


class TestNoteChecks(unittest.TestCase):
    def test_a_clean_note_passes(self):
        self.assertEqual(R.check_note(note(), PAPER, ABSTRACT, []), [])

    def test_an_invented_quote_sinks_the_note(self):
        bad = note(risultati=[{"punto": "x", "quote": "returns double"}])
        self.assertIn("citazione non presente", R.check_note(bad, PAPER, ABSTRACT, [])[0])

    def test_a_number_from_nowhere_sinks_the_note(self):
        self.assertIn("numeri senza fonte", R.check_note(note(tesi="Il retail guadagna il 7%."), PAPER, ABSTRACT, [])[0])

    def test_every_claim_is_judged_once_and_a_verdict_needs_a_quote(self):
        claims = ["Il retail compra i cali", "Rende il 9% in più"]
        one = [{"n": 1, "esito": "confermata", "quote": "retail investors buy after price declines", "nota": ""}]
        self.assertTrue(any("giudicate" in p for p in R.check_note(note(affermazioni=one), PAPER, ABSTRACT, claims)))
        two = one + [{"n": 2, "esito": "contraddetta", "quote": "", "nota": ""}]
        self.assertTrue(any("senza citazione" in p for p in R.check_note(note(affermazioni=two), PAPER, ABSTRACT, claims)))
        ok = one + [{"n": 2, "esito": "non verificabile dall'abstract", "quote": "", "nota": "Il 9% non compare."}]
        self.assertEqual(R.check_note(note(affermazioni=ok), PAPER, ABSTRACT, claims), [])


class TestReading(Base):
    def test_a_bad_note_gets_one_retry_then_is_kept(self):
        client, create = client_with(note(tesi="Il 7% in più."), note())
        rec = R.read_paper(client, PAPER, ABSTRACT, [])
        self.assertEqual((rec["status"], create.call_count), ("ok", 2))
        self.assertIn("numeri senza fonte", create.call_args.kwargs["messages"][0]["content"])
        self.assertEqual(len(G.usage_rows()), 2)

    def test_two_bad_notes_are_rejected(self):
        client, create = client_with(note(tesi="7%"), note(tesi="8%"))
        self.assertEqual(R.read_paper(client, PAPER, ABSTRACT, [])["status"], "rejected")

    def test_a_refusal_is_an_error_not_a_note(self):
        client, _ = client_with(note(), stop="refusal")
        self.assertEqual(R.read_paper(client, PAPER, ABSTRACT, [])["status"], "error")

    def test_the_call_uses_structured_output_and_fallbacks(self):
        client, create = client_with(note())
        with mock.patch.dict(os.environ, {"BZD_READER_MODEL": "claude-opus-5-5"}):
            R.read_paper(client, PAPER, ABSTRACT, [])
        kw = create.call_args.kwargs
        self.assertEqual(kw["output_config"]["format"]["type"], "json_schema")
        self.assertEqual(kw["fallbacks"], "default")
        self.assertNotIn("thinking", kw)

    def test_the_reader_runs_on_the_cheap_model(self):
        client, create = client_with(note())
        with mock.patch.dict(os.environ, {"BZD_READER_MODEL": ""}):
            R.read_paper(client, PAPER, ABSTRACT, [])
            self.assertEqual(R.model_for("ideas"), R.G.model_name())
        self.assertEqual(client.messages.create.call_args.kwargs["model"], "claude-haiku-5-5")
        self.assertIn("claude-haiku-5-5", R.estimate([PAPER])["reader"])


def stored(key="p1", **kw):
    return {"key": key, "title": "Retail Dip Buying", "year": 2021, "status": "ok", "abstract": ABSTRACT, "note": note(**kw)}


HOLDS = [{"nota": "p1", "esito": "regge", "problema": "", "quote": ""}]


def answer(idee=(), why="", review=HOLDS):
    return {"revisione": list(review), "idee": list(idee), "nessuna_idea_perche": why}


def idea(**kw):
    return {"nome": "Retail sui dip", "ipotesi": "Quando il retail compra forte un dip, rende meno.", "note": ["p1"], "mercati": ["crypto"],
            "regola": [{"variabile": "pressione_retail", "condizione": ">=", "soglia": 80}, {"variabile": "punteggio_byz", "condizione": "<=", "soglia": -50}],
            "orizzonte": "5 sedute", "confronto": "Ingressi casuali sullo stesso mercato.", "falsificazione": "Rendimento non sotto il caso a 5 sedute.", "dati_mancanti": [], "rischi": [], **kw}


class TestIdeas(Base):
    def test_a_good_idea_passes(self):
        self.assertEqual(R.check_ideas(answer([idea()]), [stored()]), [])

    def test_a_variable_missing_on_a_market_is_refused(self):
        p = R.check_ideas(answer([idea(mercati=["fx"], regola=[{"variabile": "funding", "condizione": ">=", "soglia": 80}])]), [stored()])
        self.assertIn("funding non esiste", p[0])

    def test_an_unknown_note_and_a_free_number_are_refused(self):
        p = R.check_ideas(answer([idea(note=["nope"], ipotesi="Rende il 12% in meno.")]), [stored()])
        self.assertTrue(any("note inesistenti" in x for x in p))
        self.assertTrue(any("numeri senza fonte" in x for x in p))

    def test_numbers_from_the_rule_and_the_notes_are_allowed(self):
        ok = idea(ipotesi="Con pressione 80 e 20 giorni come nel lavoro.", falsificazione="Sotto +0,75% come il panico B3.")
        self.assertEqual(R.check_ideas(answer([ok]), [stored(risultati=[{"punto": "x", "quote": "Returns over the next 20 days"}])]), [])

    def test_no_idea_is_a_valid_answer(self):
        client, _ = client_with(answer(why="Le note non reggono un setup."))
        rec = R.draft_ideas(client, [stored()])
        self.assertEqual(rec["status"], "ok")
        self.assertIn("Nessuna idea", R.ideas_page(rec))

    def test_a_flag_needs_a_real_quote_and_no_new_numbers(self):
        good = [{"nota": "p1", "esito": "forzata", "problema": "L'abstract parla solo di azioni.", "quote": "retail investors buy after price declines"}]
        self.assertEqual(R.check_review(answer(review=good), [stored()]), [])
        made_up = [{"nota": "p1", "esito": "da correggere", "problema": "Il rendimento è il 9%.", "quote": "retail investors sell"}]
        p = R.check_review(answer(review=made_up), [stored()])
        self.assertTrue(any("citazione non presente" in x for x in p))
        self.assertTrue(any("numeri senza fonte" in x for x in p))
        self.assertTrue(any("riviste: 0" in x for x in R.check_review(answer(review=[]), [stored()])))

    def test_ideas_only_from_notes_that_hold(self):
        flagged = [{"nota": "p1", "esito": "forzata", "problema": "Va oltre l'abstract.", "quote": "retail investors buy after price declines"}]
        self.assertTrue(any("nessuna delle note citate regge" in x for x in R.check_ideas(answer([idea()], review=flagged), [stored()])))

    def test_the_supervisor_sees_the_abstract_and_its_verdict_reaches_the_notes(self):
        self.assertIn(f"<abstract>{ABSTRACT}</abstract>", R.ideas_prompt([stored()]))
        flagged = [{"nota": "p1", "esito": "forzata", "problema": "Va oltre l'abstract.", "quote": "retail investors buy after price declines"}]
        client, _ = client_with(answer(review=flagged, why="Nessuna nota regge."))
        rec = R.draft_ideas(client, [stored()])
        self.assertIn("forzata", R.ideas_page(rec))
        with open(R.store() / "ideas.jsonl", "w") as f:
            f.write(json.dumps(rec) + "\n")
        self.assertIn("**Supervisore:** forzata.", R.notes_page([stored()], R.last_verdicts()))

    def test_the_supervisor_runs_rarely(self):
        from datetime import datetime, timedelta, timezone
        now = datetime(2026, 12, 1, tzinfo=timezone.utc)
        with open(R.store() / "notes.jsonl", "w") as f:
            for i in range(12):
                f.write(json.dumps(stored(key=f"p{i}")) + "\n")
        self.assertTrue(R.supervisor_due(now)[0])
        with open(R.store() / "ideas.jsonl", "w") as f:
            f.write(json.dumps({"ts": (now - timedelta(days=5)).isoformat(), "notes": [f"p{i}" for i in range(10)]}) + "\n")
        self.assertFalse(R.supervisor_due(now)[0])
        self.assertTrue(R.supervisor_due(now + timedelta(days=30))[0])


class TestCommands(Base):
    def test_paid_commands_need_the_flag(self):
        with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "k"}):
            self.assertIn("--paga", R.paid_ok(["leggi"]))
            self.assertIsNone(R.paid_ok(["leggi", "--paga"]))

    def test_the_cap_stops_paid_commands(self):
        with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "k", "BZD_LLM_BUDGET_USD": "0"}):
            self.assertIn("tetto", R.paid_ok(["leggi", "--paga"]))

    def test_without_flag_nothing_is_called(self):
        with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "k"}), mock.patch("anthropic.Anthropic") as make:
            self.assertEqual(R.main(["leggi"]), 1)
        make.assert_not_called()

    def test_a_paper_without_abstract_costs_nothing(self):
        refs = [{"key": "k", "esito": "confermato", "claims": [], "match": {"title": "T", "year": 2000, "venue": "V", "authors": ["A"], "doi": "d", "id": "W1"}}]
        (Path(self.tmp.name) / "literature").mkdir()
        (Path(self.tmp.name) / "literature" / "gemini_refs.json").write_text(json.dumps(refs))
        client, create = client_with()
        with mock.patch.object(R, "abstract_of", return_value=""), mock.patch.object(R, "DOCS", Path(self.tmp.name)):
            self.assertEqual(R.main(["leggi"], client=client, sleep=lambda _: None), 0)
        create.assert_not_called()
        self.assertEqual(R.notes()[0]["status"], "no_abstract")

    def test_a_failed_download_skips_the_paper_and_goes_on(self):
        import urllib.error
        refs = [{"key": "k", "esito": "confermato", "claims": [], "match": {"title": "T", "year": 2000, "venue": "V", "authors": ["A"], "doi": "d", "id": "W1"}}]
        (Path(self.tmp.name) / "literature").mkdir()
        (Path(self.tmp.name) / "literature" / "gemini_refs.json").write_text(json.dumps(refs))
        client, create = client_with()
        bad = urllib.error.HTTPError("u", 400, "Bad Request", {}, None)
        with mock.patch.object(R, "abstract_of", side_effect=bad), mock.patch.object(R, "DOCS", Path(self.tmp.name)):
            self.assertEqual(R.main(["leggi"], client=client, sleep=lambda _: None), 0)
        create.assert_not_called()
        self.assertEqual(R.notes(), [])

    def test_catalogue_papers_rotate_across_topics(self):
        rows = [{"title": t, "year": 2020, "venue": "V", "authors": ["A"], "url": "u" + t, "source": "OpenAlex", "cited": c, "topics": [topic]}
                for t, c, topic in (("A1", 9, "Retail e flussi"), ("A2", 8, "Retail e flussi"), ("B1", 1, "Posizioni COT"))]
        with mock.patch.object(L, "path", return_value=Path(self.tmp.name) / "cat.json"):
            (Path(self.tmp.name) / "cat.json").write_text(json.dumps(rows))
            self.assertEqual([p["title"] for p in R.to_read(2)], ["A1", "B1"])


if __name__ == "__main__":
    unittest.main()


class TestDiscover(Base):
    def write_notes(self, *rows):
        with open(R.store() / "notes.jsonl", "w") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")

    def test_follows_citations_of_relevant_notes_once_each(self):
        self.write_notes({"key": "a", "title": "A", "url": "https://doi.org/10.1/a", "status": "ok", "note": note(pertinenza="alta")},
                         {"key": "b", "title": "B", "url": "https://doi.org/10.1/b", "status": "ok", "note": note(pertinenza="bassa")},
                         {"key": "c", "title": "C", "url": "https://doi.org/10.1/c", "status": "no_abstract"})
        newer = {"title": "Newer on A", "year": 2025, "authors": ["X"], "venue": "J", "cited": 3, "url": "n", "open_url": None, "source": "OpenAlex", "topics": [L.SNOWBALL]}
        cite = mock.Mock(return_value=[newer])
        with mock.patch.object(R, "BASE", Path(self.tmp.name)):
            (Path(self.tmp.name) / "docs").mkdir()
            rows = R.discover(sleep=lambda s: None, search=lambda: ([], []), cite=cite, log=lambda m: None)
            self.assertEqual(cite.call_args_list, [mock.call("https://doi.org/10.1/a", L.SNOWBALL)])
            self.assertEqual([r["title"] for r in rows], ["Newer on A"])
            self.assertIn(L.SNOWBALL, (Path(self.tmp.name) / "docs" / "CATALOGO.md").read_text())
            cite.reset_mock()
            R.discover(sleep=lambda s: None, search=lambda: (L.load(), []), cite=cite, log=lambda m: None)
            cite.assert_not_called()

    def test_a_note_the_supervisor_rejected_is_not_followed(self):
        self.write_notes({"key": "a", "title": "A", "url": "u", "status": "ok", "note": note()})
        (R.store() / "ideas.jsonl").write_text(json.dumps({"status": "ok", "ideas": {"revisione": [{"nota": "a", "esito": "sbagliata"}]}}) + "\n")
        cite = mock.Mock(return_value=[])
        with mock.patch.object(R, "BASE", Path(self.tmp.name)):
            (Path(self.tmp.name) / "docs").mkdir()
            R.discover(sleep=lambda s: None, search=lambda: ([], []), cite=cite, log=lambda m: None)
        cite.assert_not_called()

    def test_research_leaves_a_reserve_for_the_alert_reviews(self):
        with mock.patch.object(G, "spent_this_month", return_value=4.6):
            self.assertFalse(R.room_for_research())
        with mock.patch.object(G, "spent_this_month", return_value=4.4):
            self.assertTrue(R.room_for_research())

    def test_citing_resolves_a_doi_then_asks_who_cites_it(self):
        urls = []
        def fetch(url):
            urls.append(url)
            return json.dumps({"id": "https://openalex.org/W9"} if "/works/" in url else {"results": [{"title": "Later", "publication_year": 2024, "cited_by_count": 2}]}).encode()
        with mock.patch.object(L, "fetch", fetch):
            rows = L.citing("https://doi.org/10.1/abc", L.SNOWBALL)
        self.assertIn("works/doi:10.1/abc", urls[0])
        self.assertIn("cites%3AW9", urls[1])
        self.assertEqual(rows[0]["topics"], [L.SNOWBALL])


class TestSupervisorBatches(Base):
    def test_reviews_new_notes_in_batches_most_relevant_first(self):
        with open(R.store() / "notes.jsonl", "w") as f:
            for i in range(50):
                f.write(json.dumps({"key": f"p{i:02}", "title": f"T{i:02}", "status": "ok", "note": note(pertinenza="alta" if i >= 45 else "bassa")}) + "\n")
        batch = R.supervisor_batch()
        self.assertEqual(len(batch), R.SUPERVISE_MAX_NOTES)
        self.assertEqual([n["key"] for n in batch[:5]], [f"p{i}" for i in range(45, 50)])
        (R.store() / "ideas.jsonl").write_text(json.dumps({"ts": "2026-11-24T00:00:00+00:00", "status": "ok", "notes": [n["key"] for n in batch]}) + "\n")
        self.assertEqual(len(R.supervisor_batch()), 10)

    def test_the_supervisor_waits_when_it_would_break_the_cap(self):
        with open(R.store() / "notes.jsonl", "w") as f:
            f.write(json.dumps({"key": "a", "title": "A", "status": "ok", "note": note()}) + "\n")
        with mock.patch.object(G, "spent_this_month", return_value=4.45):
            self.assertFalse(R.supervisor_fits()[0])
        with mock.patch.object(G, "spent_this_month", return_value=0.5):
            self.assertTrue(R.supervisor_fits()[0])
