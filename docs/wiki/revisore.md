---
title: Revisore statistico
kind: verifica
status: livello 1 (nel codice, gratis) dal 16 dicembre 2026; livello 2 (agente Haiku) da costruire
brief: Rilegge tutti i risultati congelati dei test storici e dà un secondo parere: correzione per test multipli su tutto il programma, soglia t > 3, fattore di Bayes minimo, p-value ricalcolati. Non cambia i verdetti.
code: bzd/revisore.py#collect, bzd/revisore.py#holm, bzd/revisore.py#bhy, bzd/revisore.py#mbf, bzd/revisore.py#statcheck, bzd/revisore.py#judge, bzd/revisore.py#run
docs: docs/REVISIONE.md, docs/letteratura/revisore/PROGETTO.md
data: data/revisore
feeds: letteratura
---
## Perché
Chiesto dall'utente il 16 dicembre 2026: «quanto siamo sicuri che i nostri dati siano solidi? Abbiamo un revisore che usa la letteratura statistica per verificare i nostri claim?». Le regole vengono dalla [[letteratura]] raccolta apposta (`docs/letteratura/revisore/PROGETTO.md`).

## Come funziona
`bzd/revisore.py#collect` legge tutti i `config/validation_*.json` e registra ogni ipotesi: confermative (con un esito nel test) e descrittive (tagli, orizzonti diversi, controlli di robustezza). Contarle tutte serve perché ogni prova in più alza la soglia per le altre. Poi, solo sulle confermative con un p-value, tutte insieme: Holm al 5% (`bzd/revisore.py#holm`) e Benjamini-Hochberg-Yekutieli all'1% (`bzd/revisore.py#bhy`), come Harvey, Liu e Zhu (2016); la soglia t > 3; il fattore di Bayes minimo exp(−Z²/2) di Harvey (2017) con la probabilità che l'effetto non ci sia a 1:1 e 4:1 (`bzd/revisore.py#mbf`); il ricalcolo di ogni p-value dal suo t e dal numero di casi (`bzd/revisore.py#statcheck`, come statcheck). I test della stessa idea su altri exchange contano come una famiglia. `bzd/revisore.py#judge` dà il parere: regge, con riserva, non più. Il risultato va in `data/revisore/registro.json` e `docs/REVISIONE.md` (`python -m bzd.revisore`).

## Primo giro (16 dicembre 2026)
179 ipotesi (101 confermative). Tutti i 79 p-value ricalcolabili tornano con t e numero di casi. Su 19 che reggevano: 11 reggono ancora (v4 N1 e N2, v9, v14 H1, v16 H2, v22, v23), 6 non più (v1 panico cripto, v3 O2, v4 N4, v12, v19, v24 binance H3), 2 non controllabili (v25, giudicato con regole senza p-value). v19 ha t 3,12 ma non passa Holm su 99 ipotesi; resta la sua famiglia (v22, v23), che regge. Le conferme che reggono sono 5 idee, non 11 risultati indipendenti.

## Limiti
Senza le serie operazione per operazione non si calcolano Sharpe deflazionato, bootstrap a blocchi e correzioni per posizioni che si accavallano: è il passo due. Il livello 1 non sa dei costi.
