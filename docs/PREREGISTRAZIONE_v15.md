# Pre-registrazione v15: il carry sul funding, aperto solo quando paga

Scritta il 9 dicembre 2026. Configurazione: `config/setups_v15.json`, SHA-256 `290803f2b06f9c10fd550d0c7fe22afed27d03196754f92685e0753338eac492`. Il codice (`bzd/v15.py`) si rifiuta di partire se lo SHA non è scritto qui; ogni parte gira una volta sola.

**Com'è nata, per trasparenza.** v14 ha trovato che incassare il funding (long spot, short perpetuo) batte i T-bill dal 2019, ma che nel 2025 e nel 2026 su Binance ha reso meno dei T-bill. Il filtro qui sotto è stato scelto dopo aver visto quei numeri anno per anno; il suo comportamento giorno per giorno sulla storia non è stato calcolato. Per questo la prova che conta è la seconda, sui dati futuri.

## La regola
Ogni giorno alle 00:00 UTC, per BTC ed ETH separatamente (metà capitale ciascuno): se il funding degli ultimi 7 giorni, portato all'anno e diviso per 1,25, è sopra il tasso dei T-bill, il carry è aperto (long spot e short perpetuo con lo stesso importo); altrimenti si sta fermi e il capitale rende come un T-bill. Ogni apertura o chiusura costa lo 0,1% del nozionale. Il capitale è il nozionale più il 25% di margine.

## H1, sulla storia di Binance (dicembre 2019 – novembre 2026)
Il carry filtrato batte il carry sempre aperto di v14? Differenza mensile, t-test a una coda, alpha 0,05.

## H2, sui dati futuri di Hyperliquid (dal 10 dicembre 2026)
Il carry filtrato, con il funding di Hyperliquid, batte i T-bill? Differenza settimanale (da giovedì a mercoledì), t-test a una coda, alpha 0,05, **un solo sguardo il 10 giugno 2027**. Prima di quella data si mostrano solo i giorni contati e la quota di giorni aperti, mai i rendimenti.

## Cosa conta come risultato
Se H2 regge, si può parlare di una seconda gamba vera accanto al bot, con una decisione dell'utente sulla cifra e sull'exchange. Il test non misura i rischi dell'exchange né la liquidazione dello short in un rialzo violento.
