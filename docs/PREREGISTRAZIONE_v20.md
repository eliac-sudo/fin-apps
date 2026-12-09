# Pre-registrazione v20: la differenza di funding tra Hyperliquid e Binance

Scritta il 9 dicembre 2026, prima di calcolare funding o rendimenti. Configurazione: `config/setups_v20.json`, SHA-256 `02362baf3ee2d9d9c138eb052c980857322af1d926797a364dacc983cdd57f0e`. Il codice (`bzd/v20.py`) si rifiuta di partire se lo SHA non è scritto qui, e gira una volta sola. Nasce dall'idea 2 di `docs/RICERCA_MERCATI_NUOVI.md`.

## La regola
Monete quotate su Hyperliquid prima del 2024 e su Binance (perpetuo in USDT) con funding dal 2024. Ogni giorno alle 00:00 UTC: se negli ultimi 7 giorni il funding di Hyperliquid ha superato quello di Binance di oltre il 10% l'anno, short su Hyperliquid e long su Binance con lo stesso importo; se è più basso di oltre il 10%, il contrario; altrimenti fermi. Il giorno dopo si incassa la differenza di funding, più lo scarto tra i prezzi delle due piattaforme. Costi 0,1% per gamba a ogni apertura o chiusura. Capitale = metà dell'importo (25% di margine su ciascuna piattaforma), diviso in parti uguali tra le monete; quello fermo non rende niente.

## Il test
Rendimento mensile sul capitale meno i T-bill, dal gennaio 2024 al novembre 2026, t-test a una coda, alpha 0,05.

## Cosa conta come risultato
Se regge serve una prova sui dati futuri. Il test non misura il rischio di due piattaforme, né la liquidazione di una gamba se il prezzo si muove molto (con il 25% di margine un +25% chiude la posizione).
