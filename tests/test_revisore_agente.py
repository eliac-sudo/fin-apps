"""Level 2 reviewer: the code, not the model, decides what survives. A fake client stands in for Haiku: nothing is spent."""
import json
from types import SimpleNamespace as NS

import pytest

from bzd import revisore_agente as A


def block(text, cites=()):
    return NS(type="text", text=text, citations=[NS(cited_text=c[1], document_title=c[0], document_index=0) for c in cites])


DOCS = [("Pre-registrazione", "Il test: t-test a una coda, alpha 0,05. Costi 0,2%.\nPeriodo 2024-01-01 → 2026-10-31."),
        ("Rapporto del revisore (livello 1 e passo due)", "Livello 1, v19/main: t 3.12; parere non più.")]


def test_parse_lines_and_attach_citations():
    blocks = [block("D1 | ok | "), block("Costi 0,2% dichiarati.", [("Pre-registrazione", "Costi 0,2%.")]), block("\nD2 | problema | Nessuna correzione.\n")]
    out = A.parse(blocks)
    assert out["D1"]["verdict"] == "ok" and out["D1"]["citations"][0]["text"] == "Costi 0,2%."
    assert out["D2"]["verdict"] == "problema" and out["D2"]["citations"] == []


def test_check_drops_what_cannot_be_verified():
    answers = {
        "D1": {"verdict": "ok", "why": "Costi 0,2% dichiarati.", "citations": [{"doc": "Pre-registrazione", "doc_index": 0, "text": "Costi 0,2%."}]},
        "D2": {"verdict": "problema", "why": "Nessuna correzione.", "citations": []},
        "D3": {"verdict": "ok", "why": "Il t è 4,75.", "citations": [{"doc": "Pre-registrazione", "doc_index": 0, "text": "Costi 0,2%."}]},
        "D4": {"verdict": "ok", "why": "Periodo fissato.", "citations": [{"doc": "Pre-registrazione", "doc_index": 0, "text": "frase inventata"}]},
        "D5": {"verdict": "forse", "why": "Boh.", "citations": []},
    }
    out = A.check(answers, DOCS)
    assert out["D1"]["verdict"] == "ok" and out["D1"]["checks"] == []
    assert out["D2"]["verdict"] == "non verificabile"  # no citation
    assert out["D3"]["verdict"] == "non verificabile" and "475" in out["D3"]["checks"][0]  # 4,75 is in no document
    assert out["D4"]["verdict"] == "non verificabile" and out["D4"]["citations"] == []  # citation not in the text
    assert out["D5"]["verdict"] == "non verificabile"


def test_compact_json_one_value_per_line():
    txt = A.compact(json.dumps({"H1": {"t": 3.1234567, "events": list(range(25))}}))
    assert "H1.t = 3.123457." in txt and "H1.events[0] = 0." in txt and "altri 5 elementi" in txt


class FakeClient:
    def __init__(self, replies):
        self.replies, self.calls = list(replies), []
        self.messages = self

    def create(self, **kw):
        self.calls.append(kw)
        return NS(content=self.replies.pop(0), stop_reason="end_turn", model=A.MODEL, _request_id="r",
                  usage=NS(input_tokens=1000, output_tokens=200, cache_creation_input_tokens=0, cache_read_input_tokens=0))


def test_review_end_to_end_with_verification(tmp_path, monkeypatch):
    monkeypatch.setattr(A, "OUT", tmp_path / "out")
    monkeypatch.setattr(A, "DOCS", tmp_path / "docs")
    monkeypatch.setattr(A, "documents", lambda ver: DOCS)
    monkeypatch.setattr(A, "files_for", lambda ver: [("x", tmp_path)])
    monkeypatch.setattr(A, "month_spent", lambda now=None: 0.0)
    monkeypatch.setattr(A.G, "log_usage", lambda *a, **k: None)
    first = [block("D1 | problema | Manca la correzione. ", [("Pre-registrazione", "Il test: t-test a una coda, alpha 0,05.")]),
             block("\nD2 | problema | Costi bassi. ", [("Pre-registrazione", "Costi 0,2%.")])]
    v1 = [block("VERA\nLa pre-registrazione non prevede correzioni.", [("Pre-registrazione", "Il test: t-test a una coda, alpha 0,05.")])]
    v2 = [block("NON VERIFICABILE\nI documenti non dicono se 0,2% è basso.")]
    client = FakeClient([first, v1, v2])
    rec = A.review("v99", client)
    assert rec["answers"]["D1"]["verdict"] == "problema" and rec["answers"]["D1"]["verification"]["result"] == "VERA"
    assert rec["answers"]["D2"]["verdict"] == "non verificabile"  # the separate check did not confirm it
    assert rec["answers"]["D13"]["verdict"] == "non verificabile"  # skipped questions are filled in
    assert len(client.calls) == 3
    sent = client.calls[0]["messages"][0]["content"]
    assert all(b["citations"] == {"enabled": True} for b in sent if b["type"] == "document")
    assert client.calls[0]["model"] == "claude-haiku-5-5"
    assert (tmp_path / "docs" / "v99.md").exists()


def test_cap_stops_spending(monkeypatch):
    monkeypatch.setattr(A, "month_spent", lambda now=None: A.MONTH_CAP)
    assert "tetto" in A.review("v19", client=object())["error"]
