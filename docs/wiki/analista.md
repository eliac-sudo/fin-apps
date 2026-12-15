---
title: Analista tecnico AI
kind: uscita
status: nell'app dal 15 dicembre 2026; giro automatico ogni sabato sui 10 mercati principali, gli altri a richiesta; descrive, non testato
brief: Un modello AI economico (Haiku) legge le ultime 140 barre di un mercato come un analista tecnico classico e disegna sul grafico trendline, canali, supporti, resistenze, figure e livelli da guardare, con un commento in italiano.
code: bzd/analista.py#read, bzd/analista.py#giro, bzd/analista.py#MAIN, bzd/analista.py#prompt, bzd/analista.py#screen, bzd/analista.py#touches, bzd/analista.py#STUDIES
data: data/analista
feeds: app
---
## Come funziona
Nella scheda Analisi tecnica, sotto il grafico, il pulsante «Chiedi all'analista» manda al modello (`claude-haiku-5-5`) le ultime 140 barre del timeframe aperto (apertura, massimo, minimo, chiusura, RSI e volume quando c'è), i livelli trovati dal codice e alcuni indicatori (`bzd/analista.py#prompt`). Le istruzioni seguono l'analisi tecnica classica (Edwards e Magee, Murphy, Bulkowski) e vietano consigli di compravendita. Il modello risponde in JSON: tendenza, linee, figure, candele, divergenze, livelli da guardare, commento e una frase di cautela.

## Giro settimanale
Ogni sabato alle 07:00 UTC, a borse chiuse e con la candela settimanale completa, il timer del server (`deploy/bzd-analista.timer`) lancia `bzd/analista.py#giro`: BTC, ETH, SOL, S&P 500, Nasdaq, oro, petrolio, EUR/USD, USD/JPY e Treasury a 10 anni (`bzd/analista.py#MAIN`), su 4 ore (solo cripto), giorno, 3 giorni e settimana. Sono 33 letture, circa 7 centesimi a settimana. Chiesto dall'utente il 15 dicembre 2026. Il resto a richiesta, col pulsante.

## Controlli del codice
`bzd/analista.py#screen` tiene solo quello che i dati permettono: numeri di barra esistenti, prezzi vicini al range, candele solo sulle ultime barre. Per ogni linea `bzd/analista.py#touches` riconta le barre che la toccano davvero e quante chiusure la attraversano; una linea con meno di 2 tocchi viene scartata. L'app mostra quanti disegni sono stati scartati.

## Costo
Circa 0,2 centesimi a lettura (prova del 15 dicembre 2026 su BTC giornaliero: 0,19 centesimi). Una lettura per mercato, timeframe e barra, salvata in `data/analista`: rivederla è gratis. Con il giro settimanale sono circa 30 centesimi al mese. Tetto mensile proprio di 1 $ (`MONTH_CAP`), dentro il budget AI dell'app.

## Quanto fidarsi
Gli studi sono divisi (`bzd/analista.py#STUDIES`, tutti nel catalogo della [[letteratura]]): Brock, Lakonishok e LeBaron (1992) trovano potere previsivo in regole semplici, svanito dopo; Lo, Mamaysky e Wang (2000) poca informazione in alcune figure; Park e Irwin (2007) più risultati positivi che negativi ma con molto data snooping; Osler (2000) supporti e resistenze utili sulle valute intraday; Marshall, Young e Rose (2006) nessun valore nelle candele. Nessuna lettura dell'analista è testata. Chiesto dall'utente il 15 dicembre 2026.
