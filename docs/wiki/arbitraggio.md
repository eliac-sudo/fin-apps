---
title: Arbitraggi
kind: fonte
status: in osservazione dal 15 dicembre 2026; niente è testato, nessun ordine
brief: Ogni minuto misura quanto i book di Kraken in valuta locale (CAD, EUR, GBP, AUD, CHF, JPY) e in stablecoin si allontanano dal prezzo giusto, e i divari di BTC ed ETH tra sei exchange al netto delle commissioni; registra tutto per il test v25 e manda un alert sui casi grandi.
code: bzd/arbitraggio.py#fiat_gaps, bzd/arbitraggio.py#cross_gaps, bzd/arbitraggio.py#step, bzd/arbitraggio.py#size_usd, bzd/arbitraggio.py#text
data: data/arbitraggio
feeds: alert-telegram
---
## Perché
Chiesto dall'utente il 15 dicembre 2026, dopo il 20–21 novembre 2026: su Kraken tutte le coppie in dollari canadesi sono crollate insieme, BTC/CAD fino a C$24.250 e USD/CAD fino a 0,30 contro un cambio vero di circa 1,40. Dalle contrattazioni pubbliche di Kraken: il distacco è durato circa 14 ore (venerdì 21:00 – sabato 10:00 UTC, banche chiuse) e circa 17,6 milioni di dollari di USD/CAD sono passati a più del 5% dal cambio vero. Dentro Kraken i prezzi restavano coerenti fra loro (BTC/CAD ≈ BTC/USD × USD/CAD di Kraken): guadagnava solo chi aveva già CAD sull'exchange, perché i depositi sono limitati a C$10.000 e lenti.

## Cosa dicono i dati di Kraken (prima occhiata, 15 dicembre 2026)
Candele giornaliere di 2 anni su 39 coppie, minimo contro minimo e massimo contro massimo del prezzo giusto: 22 giorni con un book oltre il 10% fuori dal giusto, 5 oltre il 20%. Quasi sempre una sola coppia sottile (SOL/AUD, SOL/CAD, USD/JPY, XRP/CAD…) e quasi sempre per meno di un minuto: una grossa vendita a mercato svuota il book. Volumi passati oltre il 5% dal giusto: da 20 mila a 1,2 milioni di dollari per episodio. Chi vede il divario dopo arriva tardi; l'unico modo di prenderlo è un ordine già fermo nel book, con la valuta locale già sull'exchange. Questa è l'ipotesi del test v25, non ancora fatto.

## Come funziona
Ogni minuto (`bzd/arbitraggio.py#step`): una chiamata al Ticker di Kraken per tutte le coppie, i cambi veri da Yahoo ogni 15 minuti, i migliori prezzi di BTC ed ETH su Coinbase, Bitstamp, Binance, Bybit e OKX. `bzd/arbitraggio.py#fiat_gaps` confronta ogni book in valuta locale o stablecoin con il prezzo in dollari per il cambio vero, togliendo la commissione di Kraken (0,4% a gamba); `bzd/arbitraggio.py#cross_gaps` compra al miglior ask e vende al miglior bid fra exchange diversi, togliendo entrambe le commissioni. I divari oltre l'1% vanno nel file del giorno.

## Alert
Un divario conta solo se c'è in due letture di fila. Alert su Telegram oltre il 5% sui book in valuta locale (con quanti dollari ci sono nel book oltre il giusto, `bzd/arbitraggio.py#size_usd`) e oltre l'1% fra exchange; una volta ogni 6 ore per coppia. Nessun livello di prezzo nel messaggio. Il servizio legge soltanto: nessuna chiave, nessun ordine. Un bot verrà solo dopo il test e con una decisione esplicita dell'utente sull'importo.
