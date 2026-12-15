---
title: Analista tecnico AI
kind: uscita
status: nell'app dal 15 dicembre 2026; giro automatico ogni sabato sui 10 mercati principali, gli altri a richiesta; descrive, non testato
brief: Il codice disegna con le regole dei libri classici (punti di svolta, trendline, canali, zone, doppi massimi e minimi, testa e spalle, triangoli, cunei, rettangoli, bandiere con obiettivo di misura); un modello AI economico (Haiku) sceglie i disegni che contano e spiega il quadro, su un grafico separato.
code: bzd/disegni.py#draw, bzd/disegni.py#pivots, bzd/disegni.py#trendlines, bzd/disegni.py#double_tops, bzd/disegni.py#head_shoulders, bzd/disegni.py#converging, bzd/disegni.py#flags, bzd/analista.py#apply, bzd/analista.py#read, bzd/analista.py#giro, bzd/analista.py#MAIN, bzd/analista.py#prompt, bzd/analista.py#STUDIES
data: data/analista
feeds: app
---
## Come funziona
Dal 15 dicembre 2026, dopo che l'utente ha trovato scadenti le linee disegnate a mano libera dal modello, il disegno lo fa il codice con le regole dei libri (`bzd/disegni.py`): Edwards e Magee per trendline, ruolo dei supporti e figure, Murphy per canali e obiettivi di misura, Bulkowski per i criteri numerici delle figure.
- Punti di svolta: zigzag, un massimo o un minimo vale quando il prezzo se ne allontana di 2 ATR (`bzd/disegni.py#pivots`).
- Trendline: per due minimi (o massimi) senza chiusure oltre la linea fra i due punti; contano i tocchi successivi; rotta quando una chiusura la passa di mezzo ATR (`bzd/disegni.py#trendlines`). Canale: la parallela per l'estremo opposto, se è toccata due volte.
- Zone: punti di svolta allo stesso prezzo; una zona con massimi e minimi ha cambiato ruolo. Solo quelle entro 8 ATR dal prezzo.
- Figure: doppio massimo e minimo (estremi entro il 4%, valle profonda almeno 2,5 ATR, preceduti da un trend), testa e spalle e rovesciata (spalle entro l'8%, proporzionate nel tempo), triangoli, cunei e rettangoli dalle pendenze dei lati, bandiere (asta di 5 ATR in 12 barre e pausa stretta). Ognuna con conferma (chiusura oltre valle, collo o lato), fallimento e obiettivo di misura.
Haiku riceve barre, punti di svolta e disegni con un identificativo, sceglie al massimo 6 disegni, indica il principale, può aggiungere 2 linee solo fra punti di svolta veri (ricontrollate dal codice) e scrive il commento: non scrive mai una coordinata (`bzd/analista.py#apply`). Gli identificativi spariscono dal testo. L'app li disegna nel «Grafico dell'analista», separato dal grafico dei livelli: zone come bande, linee piene fino all'ultimo tocco e tratteggiate dopo, canali riempiti, figure con etichette (SS, T, SD), collo, punto di rottura e obiettivo; la legenda evidenzia un disegno al passaggio del mouse.

## Giro settimanale
Ogni sabato alle 07:00 UTC, a borse chiuse e con la candela settimanale completa, il timer del server (`deploy/bzd-analista.timer`) lancia `bzd/analista.py#giro`: BTC, ETH, SOL, S&P 500, Nasdaq, oro, petrolio, EUR/USD, USD/JPY e Treasury a 10 anni (`bzd/analista.py#MAIN`), su 4 ore (solo cripto), giorno, 3 giorni e settimana. Sono 33 letture, circa 7 centesimi a settimana. Chiesto dall'utente il 15 dicembre 2026. Il resto a richiesta, col pulsante.

## Costo
Circa 0,2 centesimi a lettura (prova del 15 dicembre 2026 su BTC giornaliero: 0,19 centesimi). Una lettura per mercato, timeframe e barra, salvata in `data/analista`: rivederla è gratis. Con il giro settimanale sono circa 30 centesimi al mese. Tetto mensile proprio di 1 $ (`MONTH_CAP`), dentro il budget AI dell'app.

## Quanto fidarsi
Gli studi sono divisi (`bzd/analista.py#STUDIES`, tutti nel catalogo della [[letteratura]]): Brock, Lakonishok e LeBaron (1992) trovano potere previsivo in regole semplici, svanito dopo; Lo, Mamaysky e Wang (2000) poca informazione in alcune figure; Park e Irwin (2007) più risultati positivi che negativi ma con molto data snooping; Osler (2000) supporti e resistenze utili sulle valute intraday; Marshall, Young e Rose (2006) nessun valore nelle candele. Nessuna lettura dell'analista è testata. Chiesto dall'utente il 15 dicembre 2026.
