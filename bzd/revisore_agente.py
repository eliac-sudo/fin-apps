"""Statistical reviewer, level 2: Haiku reads one historical test and answers a fixed list of questions, closed book.

    python -m bzd.revisore_agente v19        # one test (a few tenths of a cent); writes data/revisore/agente/v19.json and docs/revisioni/v19.md
    python -m bzd.revisore_agente tutti      # every test with a pre-registration
    python -m bzd.revisore_agente costi      # what it has spent this month

Design in docs/letteratura/revisore/PROGETTO.md. The model gets only the test's own files (pre-registration, frozen config, results, report),
the level 1 and step two output, and the literature extracts already checked word for word (config/letteratura_revisore.json). No web.
Every answer must cite those documents through the API's citations. Then the code, not the model, decides what survives:
- an answer without a citation becomes "non verificabile";
- an answer with a number that is in none of the documents is dropped (as in bzd/agents.py);
- a citation whose text is not in its document is dropped (bzd/revisore_lit.squash);
- every "problema" is asked again on its own, without the first answer (Chain-of-Verification, Dhuliawala et al. 2024): only a "VERA"
  survives.
It never changes a verdict and never proposes a strategy. Model: Haiku 5.5, the user's choice (16 December 2026), with a monthly cap.
"""
import json, os, re, sys
from datetime import datetime, timezone
from pathlib import Path

from . import agents as G
from . import revisore_lit as L
from .recorder import BASE, load_env

MODEL = "claude-haiku-5-5"
MONTH_CAP = 1.00  # USD a month for this reviewer; the full pass over 26 tests cost 0.44 (17 Dec 2026), raised from 0.50 at the user's request
PURPOSE = "revisore"
OUT = BASE / "data" / "revisore" / "agente"
DOCS = BASE / "docs" / "revisioni"
MAX_DOC_CHARS = 60000
VERDICTS = ("ok", "problema", "non verificabile")

QUESTIONS = [  # each comes from a source in docs/letteratura/revisore/CATALOGO.md
    ("D1", "L'ipotesi ha una ragione economica scritta prima di guardare i risultati?", "Arnott, Harvey e Markowitz 2019, punto 1"),
    ("D2", "La pre-registrazione dice che cosa dei dati era già stato visto prima di congelare le regole?", "Arnott, Harvey e Markowitz 2019; Nosek e altri 2018"),
    ("D3", "Periodo, mercati e campione sono fissati prima e restano quelli nei risultati?", "Arnott, Harvey e Markowitz 2019, punto 3"),
    ("D4", "Tutte le varianti provate (soglie, orizzonti, filtri, mercati) sono contate fra le ipotesi?", "Arnott, Harvey e Markowitz 2019, punto 2; Harvey, Liu e Zhu 2016"),
    ("D5", "La correzione per test multipli dentro il test è dichiarata prima, e il rapporto del revisore dice che il risultato regge su tutto il programma?", "Harvey, Liu e Zhu 2016"),
    ("D6", "Il t del risultato principale supera 3?", "Harvey, Liu e Zhu 2016"),
    ("D7", "I casi si sovrappongono nel tempo (posizioni aperte insieme, stesse date), e il test o il revisore ne tengono conto?", "Newey e West 1987; rapporto del passo due"),
    ("D8", "I costi (commissioni, slippage, funding) sono inclusi e dichiarati prima?", "Arnott, Harvey e Markowitz 2019, punto 4"),
    ("D9", "Esclusioni di casi, mercati o valori estremi sono decise prima e scritte?", "Arnott, Harvey e Markowitz 2019, punto 3"),
    ("D10", "Il risultato dipende da pochi casi (per esempio senza i 10 migliori)?", "rapporto del revisore"),
    ("D11", "Il risultato è stabile nel tempo (anni, prima e seconda metà)?", "Arnott, Harvey e Markowitz 2019, punto 5"),
    ("D12", "È prevista una prova sui dati futuri con regole congelate prima di guardarli?", "Arnott, Harvey e Markowitz 2019, punto 4; Nosek e altri 2018"),
    ("D13", "Le frasi del rapporto storico sono coerenti con i numeri del file dei risultati?", "Nuijten e altri 2016"),
]

SYSTEM = """Sei un revisore statistico. Leggi solo i documenti che ti vengono dati: non usare conoscenze esterne, non inventare numeri, autori o articoli.
Rispondi in italiano a ogni domanda dell'elenco, una per riga, in questo formato esatto:
D<n> | <esito> | <motivo in una o due frasi>
dove <esito> è una sola di queste parole: ok, problema, non verificabile.
- ok: i documenti mostrano che il punto è rispettato.
- problema: i documenti mostrano che il punto non è rispettato o è debole.
- non verificabile: i documenti non bastano per dirlo. Usalo ogni volta che non sei sicuro.
Ogni motivo deve citare i documenti. Scrivi numeri solo se compaiono nei documenti, uguali. Non dare consigli di trading e non proporre strategie.
Non scrivere altro prima o dopo le righe D1..D13."""

VERIFY = """Sei un controllore. Leggi solo i documenti dati. Ti viene data un'affermazione su un test statistico.
Prima riga: una sola parola fra VERA, FALSA, NON VERIFICABILE. Seconda riga: una frase che cita i documenti.
VERA solo se i documenti la sostengono chiaramente."""


def files_for(ver):
    n = ver[1:]
    cand = [("Pre-registrazione", BASE / "docs" / f"PREREGISTRAZIONE_{ver}.md"), ("Configurazione congelata", BASE / "config" / f"setups_{ver}.json"),
            ("Rapporto storico", BASE / "docs" / f"{ver.upper()}_STORICO.md"),
            ("Risultati congelati", BASE / "config" / (f"validation_{ver}_storico.json" if n != "1" else "validation_v1.json"))]
    return [(t, p) for t, p in cand if p.exists()]


def compact(text):
    """JSON becomes one line per value ("H1.t = 3.12"), so a citation can point at one number instead of the whole file. Long lists
    (event by event) keep their first 20 items."""
    try:
        d = json.loads(text)
    except ValueError:
        return text
    lines = []

    def walk(x, path):
        if isinstance(x, dict):
            for k, v in x.items():
                walk(v, f"{path}.{k}" if path else str(k))
        elif isinstance(x, list):
            for i, v in enumerate(x[:20]):
                walk(v, f"{path}[{i}]")
            if len(x) > 20:
                lines.append(f"{path}: altri {len(x) - 20} elementi non mostrati.")
        else:
            v = round(x, 6) if isinstance(x, float) else x
            lines.append(f"{path} = {v}.")
    walk(d, "")
    return "\n".join(lines)


def reviewer_report(ver):
    """What level 1 and step two say about this test, as plain text."""
    out = []
    reg = BASE / "data" / "revisore" / "registro.json"
    if reg.exists():
        for r in json.loads(reg.read_text())["rows"]:
            if r["version"] == ver and r["kind"] == "confermativa":
                t = f"{r['t']:.2f}" if isinstance(r["t"], (int, float)) else "nessuno"
                p = f"{r['p']:.3g}" if isinstance(r["p"], (int, float)) else "nessuno"
                out.append(f"Livello 1, {r['id']}: esito nel test {r['outcome']}; t {t}; p {p}; parere del revisore {r['review']}"
                           + (f" ({'; '.join(r['reasons'])})" if r["reasons"] else "") + ".")
    ser = BASE / "data" / "revisore" / "serie.json"
    if ser.exists():
        for hid, r in json.loads(ser.read_text())["tests"].items():
            if hid.split("/")[0] == ver:
                d = list(r["dsr"].values())
                out.append(f"Passo due, {hid}: {r['n']} {r['unit']}; t {r['t']:.2f}; t Newey-West {r['t_newey_west']:.2f}; p bootstrap a blocchi "
                           f"{r['p_bootstrap']:.4f}; Sharpe deflazionato {d[0]:.3f} e {d[-1]:.3f}; media prima metà {100 * r['first_half']['mean']:.2f}%, "
                           f"seconda metà {100 * r['second_half']['mean']:.2f}%"
                           + (f"; media senza i 10 migliori {100 * r['mean_without_best10']:.2f}%" if r.get("mean_without_best10") is not None else "")
                           + f"; parere {r['review']}.")
    return "\n".join(out) or "Il revisore non ha righe per questo test."


def literature_text():
    rows = []
    for w in L.load():
        for q in w["quotes"]:
            names = ", ".join(a.split()[-1] for a in w["authors"][:3])
            rows.append(f"{names} ({w['year']}): «{q['text']}»")
    return "\n".join(rows)


def documents(ver):
    docs = [(t, compact(p.read_text())[:MAX_DOC_CHARS]) for t, p in files_for(ver)]
    docs.append(("Rapporto del revisore (livello 1 e passo due)", reviewer_report(ver)))
    docs.append(("Letteratura, estratti verificati parola per parola", literature_text()))
    return docs


def doc_blocks(docs):
    return [{"type": "document", "source": {"type": "text", "media_type": "text/plain", "data": text}, "title": title,
             "citations": {"enabled": True}} for title, text in docs]


def call(client, system, docs, question, purpose=PURPOSE):
    """One Haiku call with citations on. Returns (blocks, error)."""
    import anthropic
    try:
        r = client.messages.create(model=MODEL, max_tokens=16000, system=system, output_config={"effort": "medium"},
                                   messages=[{"role": "user", "content": doc_blocks(docs) + [{"type": "text", "text": question}]}])
    except anthropic.AuthenticationError:
        return None, "chiave API non valida"
    except anthropic.RateLimitError:
        return None, "limite di frequenza dell'API"
    except anthropic.BadRequestError as e:
        return None, f"richiesta rifiutata: {str(e.message)[:200]}"
    except anthropic.APIStatusError as e:
        return None, f"errore API {e.status_code}"
    except anthropic.APIConnectionError:
        return None, "API non raggiungibile"
    G.log_usage(getattr(r, "model", MODEL), r.usage, G.call_cost(MODEL, r.usage), purpose, getattr(r, "_request_id", None))
    if r.stop_reason in ("refusal", "max_tokens"):
        return None, f"risposta interrotta ({r.stop_reason})"
    return [b for b in r.content if b.type == "text"], None


def flatten(blocks):
    """Text with the citations attached to the character span they belong to."""
    text, spans = "", []
    for b in blocks:
        start = len(text)
        text += b.text
        for c in getattr(b, "citations", None) or []:
            spans.append((start, len(text), {"doc": c.document_title or c.document_index, "doc_index": c.document_index, "text": c.cited_text}))
    return text, spans


def parse(blocks):
    """The D1..D13 lines with their citations."""
    text, spans = flatten(blocks)
    out = {}
    for m in re.finditer(r"(?m)^\s*\**(D\d{1,2})\**\s*\|\s*([^|\n]+?)\s*\|\s*(.+?)(?=\n\s*\**D\d{1,2}\**\s*\||\Z)", text, re.S):
        qid, verdict, why = m.group(1), m.group(2).strip().lower(), " ".join(m.group(3).split())
        cites = [c for s, e, c in spans if s < m.end() and e > m.start()]
        out[qid] = {"verdict": verdict, "why": why, "citations": cites}
    return out


def numbers_ok(text, docs):
    allowed = set()
    for _, t in docs:
        allowed |= G.numbers_in(t)
    allowed |= {str(i) for i in range(0, 14)}  # question numbers and small counts like "D7", "due"
    return [n for n in G.numbers_in(text) if n not in allowed]


def check(answers, docs):
    """Code decides: returns the answers with the checks applied and what was dropped."""
    by_title = {t: txt for t, txt in docs}
    titles = [t for t, _ in docs]
    for qid, a in answers.items():
        notes = []
        if a["verdict"] not in VERDICTS:
            notes.append(f"esito «{a['verdict']}» non previsto")
            a["verdict"] = "non verificabile"
        good = []
        for c in a["citations"]:
            title = c["doc"] if isinstance(c["doc"], str) else titles[c["doc_index"]]
            if L.found(c["text"], by_title.get(title, "")):
                good.append({**c, "doc": title})
            else:
                notes.append("citazione non trovata nel documento: scartata")
        a["citations"] = good
        bad = numbers_ok(a["why"], docs)
        if bad:
            notes.append(f"numeri che non sono nei documenti ({', '.join(sorted(bad)[:5])}): risposta scartata")
            a["verdict"], a["why"] = "non verificabile", "risposta scartata dal controllo dei numeri"
        if a["verdict"] in ("ok", "problema") and not a["citations"]:
            notes.append("nessuna citazione: diventa non verificabile")
            a["verdict"] = "non verificabile"
        a["checks"] = notes
    return answers


def verify(client, docs, qtext, a):
    """Chain-of-Verification: the problem, stated alone, asked again without the first answer."""
    blocks, err = call(client, VERIFY, docs, f"Domanda del revisore: {qtext}\nAffermazione da controllare: {a['why']}", PURPOSE + "-verifica")
    if err:
        return "errore", err, []
    text, spans = flatten(blocks)
    first = text.strip().split("\n")[0].upper()
    word = "VERA" if first.startswith("VERA") else "FALSA" if first.startswith("FALSA") else "NON VERIFICABILE"
    return word, " ".join(text.strip().split("\n")[1:]).strip(), [c for _, _, c in spans]


def month_spent(now=None):
    month = (now or datetime.now(timezone.utc)).strftime("%Y-%m")
    return sum(r["cost_usd"] for r in G.usage_rows() if r["ts"].startswith(month) and r["purpose"].startswith(PURPOSE))


def review(ver, client=None):
    if month_spent() >= MONTH_CAP:
        return {"version": ver, "error": f"tetto mensile di {MONTH_CAP:.2f} $ raggiunto"}
    if not files_for(ver):
        return {"version": ver, "error": "nessun file del test"}
    if client is None:
        load_env()
        if not os.environ.get("ANTHROPIC_API_KEY"):
            return {"version": ver, "error": "manca la chiave API"}
        import anthropic
        client = anthropic.Anthropic()
    docs = documents(ver)
    spent0 = month_spent()
    qlist = "\n".join(f"{q} {text}" for q, text, _ in QUESTIONS)
    blocks, err = call(client, SYSTEM, docs, f"Test {ver}. Domande:\n{qlist}")
    if err:
        return {"version": ver, "error": err}
    answers = check(parse(blocks), docs)
    for q, text, _ in QUESTIONS:
        answers.setdefault(q, {"verdict": "non verificabile", "why": "nessuna risposta", "citations": [], "checks": ["domanda saltata dal modello"]})
    for q, text, _ in QUESTIONS:
        a = answers[q]
        if a["verdict"] == "problema":
            word, why, cites = verify(client, docs, text, a)
            a["verification"] = {"result": word, "why": why, "citations": cites}
            if word != "VERA":
                a["checks"].append(f"la seconda domanda separata dice {word}: problema non confermato")
                a["verdict"] = "non verificabile"
    rec = {"version": ver, "model": MODEL, "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "cost_usd": round(month_spent() - spent0, 5), "documents": [t for t, _ in docs], "answers": answers}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{ver}.json").write_text(json.dumps(rec, indent=1, ensure_ascii=False))
    DOCS.mkdir(parents=True, exist_ok=True)
    (DOCS / f"{ver}.md").write_text(markdown(rec))
    return rec


def markdown(rec):
    qs = {q: (t, src) for q, t, src in QUESTIONS}
    out = [f"# Revisione di {rec['version']} (agente, livello 2)", "",
           f"Fatta il {rec['at'][:10]} da {rec['model']} con `python -m bzd.revisore_agente {rec['version']}`, costo {rec['cost_usd']:.4f} $. "
           "Il modello ha letto solo i documenti del test, il rapporto del revisore e gli estratti verificati della letteratura. Il codice ha "
           "scartato le citazioni non trovate, le risposte con numeri non presenti nei documenti e i problemi non confermati da una seconda "
           "domanda separata. Non cambia il verdetto del test.", "",
           "| Domanda | Esito | Motivo | Citazioni | Controlli |", "|---|---|---|---|---|"]
    for q in sorted(rec["answers"], key=lambda x: int(x[1:])):
        a = rec["answers"][q]
        cites = "<br>".join(f"{c['doc']}: «{c['text'][:160].strip()}»" for c in a["citations"][:3]) or "–"
        out.append(f"| {q}. {qs.get(q, ('', ''))[0]} | **{a['verdict']}** | {a['why']} | {cites} | {'; '.join(a.get('checks', [])) or '–'} |")
    return "\n".join(out).replace("\n|", "\n|") + "\n"


def main(argv):
    cmd = argv[0] if argv else ""
    if cmd == "costi":
        print(f"spesa del mese {month_spent():.4f} $ su {MONTH_CAP:.2f} $")
        return 0
    vers = sorted({p.stem.split("_")[1] for p in (BASE / "docs").glob("PREREGISTRAZIONE_v*.md")}, key=lambda v: int(v[1:])) if cmd == "tutti" else [cmd]
    for v in vers:
        rec = review(v)
        if rec.get("error"):
            print(f"{v}: {rec['error']}")
            if "tetto" in rec["error"]:
                break
            continue
        counts = {k: sum(a["verdict"] == k for a in rec["answers"].values()) for k in VERDICTS}
        print(f"{v}: {counts}, {rec['cost_usd']:.4f} $")
    print(f"spesa del mese {month_spent():.4f} $")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
