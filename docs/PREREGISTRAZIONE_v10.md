# Pre-registrazione v10: le strategie dei video YouTube più visti

Scritta il 5 dicembre 2026, prima di far girare il test sui dati veri. Configurazione: `config/setups_v10.json`, SHA-256 `fd559785f4d3699b29a2c90918fc581805daa1687c9ad354efc1c837fcf94058`. Il codice (`bzd/v10.py`) si rifiuta di partire se lo SHA non è scritto qui, e gira una volta sola.

## La domanda
Le strategie insegnate nei video di trading più visti su YouTube guadagnano, al netto dei costi, su dati che i loro autori non hanno usato per mostrarle?

## Come sono stati scelti i video
Il 5 dicembre 2026 sette ricerche su YouTube («trading strategy», «best trading strategy», «day trading strategy», «swing trading strategy», «scalping strategy», «trading strategy that works», «simple trading strategy»), 60 risultati ciascuna. Tenuti i 15 video più visti che presentano una strategia, tra 2 e 90 minuti; esclusi i corsi generici («come iniziare», guide alle candele, corsi completi di analisi tecnica).

## Da dove vengono le regole
Le trascrizioni non si possono scaricare: YouTube blocca il server e l'utente ha preferito non scaricarle a mano. Le regole vengono quindi da fonti scritte secondarie, raccolte da un agente con ricerca web:
- traderssecondbrain.com, che scrive le regole di ogni video con i minuti citati;
- il sito di Rayner Teo (articolo con lo stesso 88,89%);
- il blog di SMB Capital, con la trascrizione del suo video;
- riassunti automatici dei video e script di TradingView.

Avvertenza: quelle fonti riportano anche i loro backtest, quasi tutti in perdita. Li abbiamo letti prima di scrivere queste regole. Le regole seguono le fonti e non sono state cambiate per i loro risultati, ma chi legge deve saperlo.

## Le 7 strategie testate

| | Video | Regola, in breve | Dati |
|---|---|---|---|
| S1 | TradingLab, «BEST MACD Trading Strategy [86% Win Rate]» | MACD 12/26/9 incrocia il segnale sotto lo zero con il prezzo sopra la EMA 200 (long), o sopra lo zero con il prezzo sotto (short); stop alla EMA 200, obiettivo 1,5 R | 1 ora, BTC, ETH, oro, EUR/USD |
| S2 | Data Trader, «The BEST 5 Minute Scalping Strategy» | la prima candela a 4 ore del giorno di New York (00–04) fa da range; una candela a 5 minuti chiude fuori, una dopo rientra: si entra contro la rottura, stop all'estremo della rottura, obiettivo 2 R, chiusura a fine giornata | 5 minuti, BTC, oro, EUR/USD |
| S3 | Rayner Teo, «88.89% Winning Rate» | S&P 500 sopra la media a 200 giorni e RSI 10 sotto 30: si compra all'apertura dopo; si esce all'apertura dopo che l'RSI supera 40, o dopo 10 giorni, o se il prezzo scende sotto la media | giornaliero, SPY con i dividendi, 1996–2026 |
| S4 | Data Trader, «EASY Scalping Strategy For Daytrading Forex» | candela engulfing con il prezzo sopra la EMA 200 e l'RSI 14 sopra 50 (long), o il contrario; stop oltre la candela, obiettivo 2 R | 15 minuti, BTC, ETH, oro, EUR/USD |
| S5 | The Trade Room, «Scalping 9 e 15 EMA» | EMA 9 sopra la 15, tutte e due in salita (più di 0,3 ATR in 3 candele), candela forte (corpo almeno 60%) che chiude sopra tutte e due; si entra alla rottura del suo massimo entro 3 candele, stop al suo minimo, obiettivo 2 R | 5 minuti, BTC, ETH, oro, EUR/USD |
| S6 | Stock Learners, «Best Trading Strategy For Beginners - Scalping» | il prezzo tocca il massimo di ieri, poi la prima candela rossa a 1 minuto entro 30; si entra alla rottura del suo minimo entro 10 minuti, stop all'estremo dal tocco, obiettivo 2 R. Al contrario sul minimo di ieri | 1 minuto, oro, BTC, ETH |
| S7 | Brad Goh, «The Scalping Strategy Used By Funded Traders» | trend a 1 ora (massimi e minimi crescenti, frattali di 2 candele); a 5 minuti chiusura oltre l'ultimo massimo, ritorno sul livello entro 20 candele con chiusura dal lato giusto, poi engulfing: si entra, stop oltre la candela, obiettivo 2 R | 5 minuti, oro, BTC, ETH, EUR/USD |

Ipotesi fatte dove il video non è preciso: S5 lascia fuori il controllo incrociato con il BankNifty (non c'è un secondo indice). S6 mette l'obiettivo a 2 R al posto di «il primo swing» e fa un solo tentativo per livello al giorno. Le altre sono scritte in `config/setups_v10.json`.

Non testati, con il motivo nella configurazione: i video basati su zone disegnate a giudizio (The Trading Channel, TradingLab «The Only Trading Strategy», Brad Goh sull'oro, MambaFx), la lettura del book di SMB Capital, Ross Cameron (serve uno scanner delle small cap USA all'apertura, senza dati gratuiti), la panoramica di Data Trader (22 concetti, non una strategia) e il video di Brad Goh di cui non si trovano le regole.

## Dati
- Candele a 1 minuto di Binance (archivio pubblico gratuito), dal 1° gennaio 2021 al 31 ottobre 2026: BTC/USDT, ETH/USDT, PAXG/USDT al posto dell'oro, EUR/USDT al posto di EUR/USD. Sono sostituti: sono più sottili del mercato vero e il loro prezzo può discostarsi un poco.
- SPY giornaliero da Yahoo, corretto per i dividendi, dal 1996.
- Nessuno di questi dati è stato guardato con le regole prima del test. Il codice è stato provato solo su prezzi finti, e lì le strategie danno circa zero, come devono.

## Costi e regole di simulazione
- Costo andata e ritorno: BTC ed ETH 0,10% (commissioni da taker più slittamento), oro 0,03%, EUR/USD 0,01%, SPY 0,02%.
- Un'operazione con lo stop più vicino di due volte il costo viene saltata: nessun trader la prenderebbe.
- Se una candela tocca sia lo stop sia l'obiettivo, conta lo stop. Un ordine stop si riempie al tocco del livello, o all'apertura se il prezzo apre oltre.
- Un'operazione alla volta per mercato. Le strategie intraday chiudono a fine giornata (UTC; per S2 a fine giornata di New York).

## Il test
- Misura: R netto per operazione (1 R = distanza tra entrata e stop). Per S3, che non ha stop, il rendimento netto meno quello medio di SPY negli stessi giorni, cioè quanto rende più del semplice tenere SPY.
- Somma per mese su tutti i mercati di una strategia; t-test a una coda sulla media mensile (ipotesi nulla: media ≤ 0).
- Correzione di Holm sulle 7 strategie, alpha 0,05. Sotto 30 operazioni: «non informativa».
- Si riportano anche, solo come descrizione, la percentuale di operazioni vincenti (da confrontare con quella dichiarata nei video), il risultato senza costi e il dettaglio per mercato.

## Cosa conta come risultato
«Supportata» se il p del suo t-test passa la soglia di Holm. Una strategia supportata non diventa un segnale dell'app: servirebbe prima una prova sui dati futuri, come per v8 e v9.
