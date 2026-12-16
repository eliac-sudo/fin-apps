---
title: Letteratura scientifica
kind: fonte
status: catalogo, poco letto
brief: 334 lavori da OpenAlex e arXiv su 12 temi, più il report di Gemini caricato dall'utente.
code: bzd/literature.py#search_openalex, bzd/literature.py#search_arxiv, bzd/literature.py#check, bzd/revisore_lit.py#check, bzd/revisore_lit.py#squash
docs: docs/CATALOGO.md, docs/letteratura/revisore/CATALOGO.md, docs/letteratura/revisore/PROGETTO.md, docs/letteratura/REPORT_GEMINI.md, docs/letteratura/VERIFICA_REPORT_GEMINI.md
data: data/literature
feeds: ricerca
---
## In breve
Il catalogo dice quali lavori esistono davvero su ciò che BZD fa, così che un riassunto si possa controllare contro un record reale. Niente LLM nella raccolta.

## Stato
Tutti i 17 lavori citati da Gemini esistono (`docs/letteratura/VERIFICA_REPORT_GEMINI.md`), ma il report è quasi tutto su azioni USA. Le note di lettura sono il lavoro della [[ricerca]].

## Letteratura statistica per il revisore
Dal 16 dicembre 2026, su richiesta dell'utente («raccogliamo tutta la letteratura statistica, leggiamo bene, deve essere based, non allucinare»): 57 lavori su test multipli, Sharpe deflazionato e overfitting dei backtest, bootstrap per dati dipendenti, studi di evento, repliche, p-value e pre-registrazione, e su come funzionano i revisori automatici (`config/letteratura_revisore.json`, elenco in `docs/letteratura/revisore/CATALOGO.md`). Titoli, autori, riviste e DOI vengono da OpenAlex, Crossref o arXiv. 23 letti nel testo completo (pagine degli autori, archivi aperti); gli altri solo nell'abstract, perché SSRN, NBER e Wiley bloccano i programmi e non li aggiriamo. I testi stanno in `data/literature/revisore/`, non nel repository pubblico.

Ogni citazione è controllata parola per parola sul testo da `bzd/revisore_lit.py#check` (confronta solo lettere e cifre, così a capo, trattini e legature del PDF non contano: `bzd/revisore_lit.py#squash`). Le formule usate dal revisore vengono dal codice pubblicato dagli autori e sono verificate rifacendo i loro esempi (Sharpe deflazionato 0,9004 con 100 prove, Sharpe probabilistico 0,95, track record minimo 59,895 mesi, fattore di Bayes minimo 0,135). L'impostazione del revisore, a due livelli (controlli nel codice gratis che decidono; agente a pagamento «a libro chiuso» che aggiunge obiezioni con citazioni controllate), è in `docs/letteratura/revisore/PROGETTO.md`.

