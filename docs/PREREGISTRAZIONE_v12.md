# Pre-registrazione v12: dopo un crollo cripto oltre 3σ, non comprare

Configurazione: `config/setups_v12.json`, SHA-256 `ca5b610d628777f78750a9e7c6f915167488d27ad920c580b08e342942eb4f45`. Il codice (`bzd/v12.py`) si rifiuta di partire se lo SHA non è scritto qui, e gira una volta sola.

**Com'è nata, per trasparenza.** Il 9 dicembre 2026 l'utente ha chiesto di guardare la volatilità di BTC, gli eventi a 1, 2 e 3 deviazioni standard e il rientro di 1σ. Su BTC (dati a 1 minuto, 2021–2026) il rientro non dà vantaggio; l'unico risultato fuori dal rumore era che dopo un crollo giornaliero oltre 3σ comprare perde (−1,09% a trade, t −2,5, 26 casi). È un risultato esplorativo, trovato guardando molte combinazioni. La regola qui sotto è stata scritta e marcata con SHA-256 **prima** di guardare ETH, SOL e le altre monete, nella cartella di lavoro della sessione; il testo originale è riportato in fondo, invariato. Questa pagina e la configurazione sono state scritte nel repository dopo quella prima esecuzione, con le stesse regole e i dati fermati all'8 dicembre 2026: `python -m bzd.v12 storico --confirm` ripete lo stesso calcolo.

## La domanda
Dopo un giorno in cui una cripto scende più di 3 volte la sua volatilità normale, il prezzo continua a scendere nei 5 giorni dopo? Se sì, comprare subito dopo un crollo è un errore.

## Le regole
- Candele giornaliere UTC ricostruite dalle 4 ore, tutta la storia fino all'8 dicembre 2026.
- σ = deviazione standard dei rendimenti logaritmici giornalieri dei 30 giorni prima (il giorno stesso escluso).
- Evento: rendimento del giorno sotto −3σ.
- Trade: short alla chiusura del giorno del crollo, uscita alla chiusura di 5 giorni dopo, senza stop né target (così non c'è il dubbio su cosa tocca prima dentro la candela). Costi 0,10%.
- Un trade alla volta per moneta.

## Il test
- **Principale:** ETH e SOL insieme. Passa se lo short rende in media più di zero al netto e t ≥ 2,0.
- **Secondario, solo descrittivo:** le altre 6 cripto dello storico (BNB, XRP, DOGE, ADA, AVAX, LINK); eventi nei giorni con e senza crollo di BTC; quanto pesano i 3 mesi migliori; una media per mese.
- BTC è riportato solo come riferimento: è da lì che viene l'idea.

## Cosa conta come risultato
Se passa, non diventa un bot né un alert: al più un filtro («dopo un crollo di tutto il mercato, aspettare prima di comprare») da provare sui dati futuri.

## Testo originale, scritto prima di guardare ETH e SOL (SHA-256 17d753f31843490037fe091997164059cbb769d3f76ae29d73956ae156fc93d7)

```
# Pre-registrazione: "dopo un crollo oltre 3σ non comprare" (scritta 2026-12-09, prima di guardare ETH/SOL)

Origine: BTC giornaliero 2021–2026, fade dopo ribasso >3σ −1,09% (t −2,5, n=26), follow +0,89%. Esplorativo, molte combinazioni guardate.

Regola congelata
- Candele giornaliere UTC ricostruite dalle 4h (data/hist/crypto/<COIN>_candles_4h.csv.gz), tutta la storia disponibile.
- r_t = ln(C_t / C_{t-1}); σ_t = dev. std di r nei 30 giorni prima di t (t escluso).
- Evento: r_t < −3·σ_t.
- Trade: SHORT alla chiusura di t, uscita alla chiusura di t+5 (nessuno stop/target: niente ambiguità intraday). Costi 0,10% andata+ritorno.
- Un trade alla volta per moneta: un evento durante un trade aperto si salta.

Test principale: ETH e SOL insieme. Passa se rendimento medio netto dello short > 0 e t ≥ 2,0.
Secondario (solo descrittivo): BNB, XRP, DOGE, ADA, AVAX, LINK insieme; ETH con la regola TP 1σ / SL 1σ / 5 giorni sul percorso a 1 minuto (come BTC);
quota di eventi che cadono in giorni senza evento BTC (indipendenza).
Si esegue una volta. Nessuna modifica dopo aver visto i risultati.
```
