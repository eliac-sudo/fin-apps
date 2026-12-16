---
title: Revisore statistico
kind: verifica
status: livello 1 e passo due (nel codice, gratis) dal 16 dicembre 2026; livello 2 (agente Haiku) da costruire
brief: Rilegge tutti i risultati congelati dei test storici e dà un secondo parere: correzione per test multipli su tutto il programma, soglia t > 3, fattore di Bayes minimo, p-value ricalcolati. Non cambia i verdetti.
code: bzd/revisione_serie.py#robust, bzd/revisione_serie.py#optimal_block, bzd/revisione_serie.py#bootstrap_p, bzd/revisione_serie.py#newey_west_t, bzd/revisione_serie.py#verdict, bzd/revisore.py#collect, bzd/revisore.py#holm, bzd/revisore.py#bhy, bzd/revisore.py#mbf, bzd/revisore.py#statcheck, bzd/revisore.py#judge, bzd/revisore.py#run
docs: docs/REVISIONE.md, docs/REVISIONE_SERIE.md, docs/letteratura/revisore/PROGETTO.md
data: data/revisore
feeds: letteratura
---
## Perché
Chiesto dall'utente il 16 dicembre 2026: «quanto siamo sicuri che i nostri dati siano solidi? Abbiamo un revisore che usa la letteratura statistica per verificare i nostri claim?». Le regole vengono dalla [[letteratura]] raccolta apposta (`docs/letteratura/revisore/PROGETTO.md`).

## Come funziona
`bzd/revisore.py#collect` legge tutti i `config/validation_*.json` e registra ogni ipotesi: confermative (con un esito nel test) e descrittive (tagli, orizzonti diversi, controlli di robustezza). Contarle tutte serve perché ogni prova in più alza la soglia per le altre. Poi, solo sulle confermative con un p-value, tutte insieme: Holm al 5% (`bzd/revisore.py#holm`) e Benjamini-Hochberg-Yekutieli all'1% (`bzd/revisore.py#bhy`), come Harvey, Liu e Zhu (2016); la soglia t > 3; il fattore di Bayes minimo exp(−Z²/2) di Harvey (2017) con la probabilità che l'effetto non ci sia a 1:1 e 4:1 (`bzd/revisore.py#mbf`); il ricalcolo di ogni p-value dal suo t e dal numero di casi (`bzd/revisore.py#statcheck`, come statcheck). I test della stessa idea su altri exchange contano come una famiglia. `bzd/revisore.py#judge` dà il parere: regge, con riserva, non più. Il risultato va in `data/revisore/registro.json` e `docs/REVISIONE.md` (`python -m bzd.revisore`).

## Primo giro (16 dicembre 2026)
179 ipotesi (101 confermative). Tutti i 79 p-value ricalcolabili tornano con t e numero di casi. Su 19 che reggevano: 9 reggono ancora (v9, v14 H1, v16 H2, v22, v23), 2 con riserva (v4 N1 e N2: la statistica regge, ma dopo i costi perdono), 6 non più (v1 panico cripto, v3 O2, v4 N4, v12, v19, v24 binance H3), 2 non controllabili (v25, giudicato con regole senza p-value). v19 ha t 3,12 ma non passa Holm su 99 ipotesi; la stessa idea regge su Binance e Bybit (v22, v23). Le conferme che reggono sono 5 idee, non 11 risultati indipendenti. Decisione dell'utente: l'app e gli alert restano come sono (O2 compare ancora come superato).

## Passo due: le serie
`bzd/revisione_serie.py` ricostruisce con il codice di ogni test, dai dati già sul server, la serie su cui il test fu giudicato, e controlla che il t ricostruito sia quello congelato (lo è per tutti). Poi: t di Newey-West (`bzd/revisione_serie.py#newey_west_t`), p del bootstrap stazionario a blocchi con la lunghezza di Politis e White, riscritta dal codice di `arch` (`bzd/revisione_serie.py#optimal_block`, `bzd/revisione_serie.py#bootstrap_p`), Sharpe deflazionato con tutte le prove del programma, prima metà contro seconda, media senza i 10 casi migliori (`bzd/revisione_serie.py#robust`). Parere in `bzd/revisione_serie.py#verdict`, risultati in `docs/REVISIONE_SERIE.md`.

Al 16 dicembre 2026: reggono tutto v22 H1, v23 H1 e H2 (short sulle monete nuove, anche senza i 10 casi migliori) e v16 H2 (solo 30 settimane). v14 H1 regge ma è in calo: +1,1% al mese nella prima metà, +0,1% nella seconda. Con riserva v22 H2 e v4 N1, N2: Sharpe deflazionato sotto 0,95. v9 non è una serie nel tempo, quindi non si ricostruisce.

## Limiti
Lo Sharpe deflazionato usa la varianza degli Sharpe sotto l'ipotesi nulla, perché non abbiamo le serie di tutte le prove. Il livello 1 vede i costi solo dove il file del test ha il guadagno netto.
