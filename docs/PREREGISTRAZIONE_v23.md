# Pre-registrazione v23: le monete appena quotate su Bybit, e quali scendono di più

Scritta il 9 dicembre 2026, prima di guardare qualsiasi prezzo di Bybit. Configurazione: `config/setups_v23.json`, SHA-256 `a33f2ed9c3fd7a7fc1e9f98a9a17f68d641d107c7abd96bdb5ad804a0ee52de3`; elenco delle monete dei programmi Binance: `config/v23_programmi_binance.json`, SHA-256 `9da7b457f0d75d446bb1fb0164a12f2bdf1a20bd3595e792d28c13ad563fbeca`. Il codice (`bzd/v23.py`) si rifiuta di partire se gli SHA non sono scritti qui, e gira una volta sola.

## Perché
Lo short sulle monete appena quotate ha retto su Hyperliquid (v19) e su Binance (v22). Qui si prova su un terzo exchange e si cercano le monete che scendono di più, per ridurre il rischio delle code. OKX è escluso: la sua API non restituisce i mercati chiusi, quindi vedrebbe solo i sopravvissuti.

## La regola
La stessa di v22, sui perpetui USDT di Bybit dal 2021 al 2026, comprese le monete poi tolte; funding di Bybit.

## Le ipotesi
- **H1:** tutte le quotazioni di Bybit; media per mese di quotazione maggiore di zero.
- **H2:** solo le monete che Binance non ha quotato nei 30 giorni prima o dopo: una prova indipendente da v22.
- **H3:** le monete salite di più nei primi due giorni (sopra la mediana) scendono di più delle altre.
- **H4:** le monete con il funding più alto nei primi due giorni scendono di più delle altre.
- **H5 (la domanda dell'utente):** su Binance, dal 2023, le monete dei programmi Binance (Launchpool, Launchpad, HODLer Airdrops, Megadrop: 111 monete dagli annunci) scendono più delle altre. Il risultato complessivo di v22 è già stato visto, questa divisione no.

Correzione di Holm sulle cinque, alpha 0,05.

## Cosa conta come risultato
Se H1 e H2 reggono, lo short sulle monete nuove ha retto su tre exchange. Se H3, H4 o H5 reggono, quel filtro va in prova sui dati futuri insieme a v22.

## Emendamento del 9 dicembre 2026: la prova sui dati futuri su Bybit
Scritto dopo aver visto il risultato storico (H1 e H2 reggono, i filtri no), prima che esista qualsiasi quotazione del periodo di prova. Configurazione: `config/setups_v23_futuro.json`, SHA-256 `58e2610f4750c30a2c5e69e9318127715041e342fc695b901976f2cbfb299965`. Solo sulla carta.

- **Cosa:** la regola di H1 sulle monete quotate su Bybit dal 10 dicembre 2026, comprese quelle poi tolte. Corre accanto a quella di Binance (v22), con gli stessi tempi.
- **Test:** media per settimana di quotazione, t-test a una coda; sotto 15 settimane lo sguardo non è informativo.
- **Due sguardi:** il 10 luglio 2027 sulle quotazioni fino al 31 maggio (p ≤ 0,005); se non basta, giudizio finale il 10 gennaio 2028 sulle quotazioni fino al 30 novembre 2027 (p ≤ 0,048).
- **Prima del giudizio:** `python -m bzd.v23 stato` mostra solo quante monete nuove sono state quotate.
