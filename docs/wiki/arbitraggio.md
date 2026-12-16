---
title: Arbitraggi
kind: fonte
status: in osservazione dal 15 dicembre 2026 (Kraken) e dal 16 dicembre 2026 (17 piazze, DEX e token); v25 storico regge (esplorativo), prova sui dati futuri sulla carta dal 16 dicembre 2026; nessun ordine
brief: Ogni minuto misura quanto i book di Kraken in valuta locale (CAD, EUR, GBP, AUD, CHF, JPY) e in stablecoin si allontanano dal prezzo giusto, e i divari di BTC ed ETH tra sei exchange al netto delle commissioni; registra tutto per il test v25 e manda un alert sui casi grandi.
code: bzd/arbmulti.py#read_all, bzd/arbmulti.py#gaps, bzd/arbmulti.py#usd_books, bzd/arbmulti.py#korea, bzd/arbmulti.py#tokens, bzd/arbmulti.py#step, bzd/arbmulti.py#riepilogo, bzd/v25.py#simulate, bzd/v25.py#screen, bzd/v25.py#Forward, bzd/arbitraggio.py#fiat_gaps, bzd/arbitraggio.py#cross_gaps, bzd/arbitraggio.py#step, bzd/arbitraggio.py#size_usd, bzd/arbitraggio.py#text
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

## Test v25 (15 dicembre 2026)
Pre-registrazione `docs/PREREGISTRAZIONE_v25.md`, risultati `docs/V25_STORICO.md`. Regola: un acquisto fermo da 1.000 dollari a −5% dal prezzo giusto (Binance al minuto per il cambio vero del giorno prima) su 37 coppie di Kraken in CAD, EUR, GBP, AUD, CHF, JPY, eseguito solo se una contrattazione vera passa sotto, rivenduto subito sul book in dollari, 1,15% di costi (`bzd/v25.py#simulate`).

Storico gennaio 2025 – novembre 2026: 236 esecuzioni in 101 coppie-giorno, +4,0% netto medio, 7.138 dollari di guadagno, di cui 3.418 dal solo crollo CAD del 20–21 novembre 2026. Senza quell'episodio 3.720 dollari in 75 giorni diversi, quasi ogni mese: +5,3% l'anno sul capitale fermo (37.000 dollari), contro circa il 4% del T-bill. H1 e H2 reggono. Quasi tutto viene dai book in CAD e da SOL/AUD.

Quanto fidarsi: è esplorativo, la lista degli episodi era già vista. I p-value minuscoli dicono poco: un ordine a −5% che si esegue guadagna quasi per costruzione, la vera incertezza è se le esecuzioni sarebbero davvero avvenute. Il margine sul T-bill è piccolo (circa 1,3 punti l'anno) e non conta il rischio di tenere valute estere e denaro sull'exchange. A −3% il rendimento sale (+10% l'anno), ma lì l'errore del cambio del giorno prima pesa di più; a −10% e −20% scende.

Prova sui dati futuri: il servizio `bzd-v25` applica la stessa regola sulla carta alle contrattazioni pubbliche di Kraken lette con un cursore (`bzd/v25.py#Forward`); sguardi il 30 giugno 2027 (almeno 10 esecuzioni) e il 31 dicembre 2027.

## Tutti gli exchange, le DEX e i token (dal 16 dicembre 2026)
Chiesto dall'utente il 16 dicembre 2026: tenere d'occhio tutti gli exchange e le DEX più noti, cripto e asset tokenizzati, e rilevare le discrepanze di prezzo importanti; un bot che opera è solo un'idea, da valutare se le occasioni si ripetono. `bzd/arbmulti.py` gira in un thread del servizio `bzd-arbitraggio`, una lettura al minuto:
- **Exchange:** Binance, Bybit, OKX, KuCoin, Gate, MEXC, Bitget, HTX, Bitfinex, Crypto.com, Bitstamp, Kraken leggono tutto il ticker con una sola chiamata; Coinbase solo le 10 monete più grandi, una chiamata ciascuna. Prezzi in USD, USDT e USDC, portati in dollari con USDT/USD e USDC/USD di Kraken.
- **DEX, ogni 5 minuti:** Jupiter (Solana: SOL e gli xStocks verificati, scelti dalle etichette di Jupiter perché esistono copie false con lo stesso nome) e ParaSwap (Ethereum: ETH, WBTC, PAXG, XAUT, LINK, UNI, AAVE, ONDO), con prezzi eseguibili per 5.000 $, commissioni del pool e gas compresi.
- **Corea:** Upbit e Bithumb in won al cambio vero, a parte: il premio coreano resta aperto per settimane per i controlli sui capitali, quindi si guarda e non manda alert.
- **Token:** azioni tokenizzate (xStocks, che finiscono in x; Ondo, che finiscono in on) contro l'azione su Yahoo, solo informativo a mercato chiuso; PAXG e XAUT contro il future dell'oro, che di solito sta 0,5–1% sopra.

Per ogni asset (una lista di circa 50 monete, l'oro e le azioni tokenizzate) trova dove costa meno comprare e dove si vende meglio dopo le commissioni taker (`bzd/arbmulti.py#gaps`). Scarta i book con meno di 1.000 $ in cima e meno di 250.000 $ al giorno, quelli con forbice sopra il 2% (book vuoti o fermi: HTX su PAXG il 16 dicembre aveva 6%) e i prezzi a più del 25% dalla mediana degli altri (probabilmente un altro token con lo stesso nome). Alert su Telegram da +1% netto tra exchange e +1,5% con una DEX, se il divario regge due letture, una volta ogni 6 ore per coppia. Registro in `data/arbitraggio/multi/`; `bzd/arbmulti.py#riepilogo` conta per ogni coppia gli episodi sopra l'1%, i minuti e il più lungo, per vedere se le occasioni si ripetono. Nell'app: scheda «Arbitraggi» nel Laboratorio.

Limiti: prelievi, reti e tempi di trasferimento non sono contati; un divario che dura ore è quasi sempre un portafoglio chiuso. Le commissioni sono quelle del primo livello. Alla prima lettura, il 16 dicembre 2026 a mezzanotte, nessun divario era positivo dopo le commissioni.
