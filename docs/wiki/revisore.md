---
title: Revisore statistico
kind: verifica
status: livello 1 e passo due (nel codice, gratis) dal 16 dicembre 2026; livello 2 (agente Haiku, a richiesta, tetto 1 $ al mese) eseguito su tutti i 26 test il 17 dicembre 2026
brief: Rilegge tutti i risultati congelati dei test storici e dà un secondo parere: correzione per test multipli su tutto il programma, soglia t > 3, fattore di Bayes minimo, p-value ricalcolati. Non cambia i verdetti.
code: bzd/revisore_agente.py#review, bzd/revisore_agente.py#check, bzd/revisore_agente.py#verify, bzd/revisore_agente.py#documents, bzd/revisione_serie.py#robust, bzd/revisione_serie.py#optimal_block, bzd/revisione_serie.py#bootstrap_p, bzd/revisione_serie.py#newey_west_t, bzd/revisione_serie.py#verdict, bzd/revisore.py#collect, bzd/revisore.py#holm, bzd/revisore.py#bhy, bzd/revisore.py#mbf, bzd/revisore.py#statcheck, bzd/revisore.py#judge, bzd/revisore.py#run
docs: docs/REVISIONE.md, docs/REVISIONE_SERIE.md, docs/revisioni/README.md, docs/letteratura/revisore/PROGETTO.md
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

## Livello 2: l'agente
`bzd/revisore_agente.py#review` fa leggere a Haiku 5.5 (scelta dell'utente: «usiamo solo Haiku ovunque per ora») i file di un test, convertiti in testo (`bzd/revisore_agente.py#documents`: pre-registrazione, configurazione, rapporto storico, risultati una riga per valore), il rapporto del revisore e gli estratti verificati della [[letteratura]], con le citazioni dell'API attive e niente web. Risponde a 13 domande fisse (ok, problema, non verificabile). Poi decide il codice (`bzd/revisore_agente.py#check`): senza citazione diventa non verificabile; una citazione che non è nel documento si scarta; un numero che non è in nessun documento fa scartare la risposta; ogni «problema» viene richiesto da solo, senza la prima risposta (`bzd/revisore_agente.py#verify`), e resta solo se torna VERA. Costo: circa 1,7 centesimi a test con la verifica, tetto 1 $ al mese (alzato da 0,50 $ il 17 dicembre 2026). Le risposte sono obiezioni da valutare, non verdetti (decisione dell'utente). Risultati in `data/revisore/agente/` e `docs/revisioni/`. `python -m bzd.revisore_agente v19` (o `tutti`).

Prova su v19 (16 dicembre 2026, 1 centesimo): 9 ok e 4 problemi confermati: nessuna correzione per test multipli nella pre-registrazione (e non passa quella su tutto il programma), posizioni di 30 giorni che si sovrappongono, slippage e costo del prestito non misurati, e numeri del rapporto storico che non sono nel file dei risultati né nel codice («senza le 10 migliori +8,8%», le due metà +13,3% e +17,9%, «il 12% ha perso più della metà»): controllato a mano, è vero.

Giro completo (16–17 dicembre 2026, 0,44 $, più della stima di 0,30 $ per le domande di verifica): i problemi confermati più frequenti sono la correzione per test multipli non dichiarata o non retta su tutto il programma (19 test), nessun meccanismo economico scritto prima (16), costi incompleti, soprattutto lo slippage (15), t sotto 3 (14), casi sovrapposti (10) e risultati non stabili nel tempo (10). 33 problemi non sono stati confermati dalla seconda domanda e il codice li ha scartati. Haiku a volte legge male e cambia un po' le risposte da un giro all'altro: sono obiezioni da leggere, non verdetti. Riepilogo in `docs/revisioni/README.md`.

## Limiti
Lo Sharpe deflazionato usa la varianza degli Sharpe sotto l'ipotesi nulla, perché non abbiamo le serie di tutte le prove. Il livello 1 vede i costi solo dove il file del test ha il guadagno netto.
