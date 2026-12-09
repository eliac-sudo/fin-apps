# Pre-registrazione v17: tre premi al rischio conosciuti

Scritta il 9 dicembre 2026, prima di calcolare qualsiasi rendimento. Configurazione: `config/setups_v17.json`, SHA-256 `0f2f902a84fca2512fbb4e159de024ea5a5fb9c46a75772e5293dfce591959df`. Il codice (`bzd/v17.py`) si rifiuta di partire se lo SHA non è scritto qui, e gira una volta sola.

## Perché
In v14 e v16 ha retto solo chi incassa un premio (il funding), mentre indovinare la direzione non ha mai retto. L'utente ha chiesto di cercare altri premi. Sono tre strategie note e pubblicate: qui si guarda se pagano ancora, su periodi in gran parte successivi agli studi che le hanno rese famose. Prima di fissare le regole sono state controllate solo le date di inizio e fine di ogni serie, non i valori.

## H1, carry delle valute G10 (2010 – novembre 2026)
Ogni fine mese si ordinano 10 valute (dollaro australiano, canadese, neozelandese e americano, yen, sterlina, franco svizzero, corona norvegese e svedese, euro) per tasso a 3 mesi. Long sulle 3 con il tasso più alto, short sulle 3 con il più basso, per un mese. Il rendimento è il cambio più la differenza di tasso; costi 0,02% al mese. Tassi OECD da FRED presi con due mesi di ritardo (quelli davvero noti in quel momento), cambi da FRED.
Studi di riferimento: Lustig, Roussanov e Verdelhan (2011), dati fino al 2009. Il 1999–2009 è riportato solo come descrizione.

## H2, vendere put sull'S&P 500 (2010 – novembre 2026)
L'indice Cboe PUT vende ogni mese put at-the-money a un mese sull'S&P 500, con la garanzia in T-bill. Rende più di quanto spiega la sua esposizione al mercato? Si misura con l'alpha della regressione sul rendimento di SPY, tutti e due meno i T-bill, con errori Newey-West.

## H3, base dei future trimestrali cripto (scadenze da giugno 2019 a settembre 2026)
Il giorno dopo ogni scadenza trimestrale si compra BTC o ETH e si vende il future trimestrale successivo di Deribit, fino alla sua scadenza. Il guadagno (prezzo del future sopra lo spot) è fissato all'entrata. Capitale = importo × 1,25, costi 0,15%. Confronto con i T-bill degli stessi giorni.

## Il test
Per ciascuna ipotesi un t-test a una coda (ipotesi nulla: nessun premio). Holm sulle tre, alpha 0,05.

## Cosa conta come risultato
Un premio che regge è un candidato, non un segnale: servirebbe una prova sui dati futuri prima di metterci soldi, e una decisione dell'utente sulla cifra. Il test non misura il rischio di controparte (exchange, broker) né le tasse.
