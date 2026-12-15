# Pre-registrazione v25: ordini fermi sotto il prezzo giusto nei book sottili di Kraken

Scritta il 15 dicembre 2026 (sera, UTC), prima di calcolare qualsiasi esecuzione o guadagno. Configurazione: `config/setups_v25.json`, SHA-256 `c58de45a2c8dde855041a0ac0f06f3812080876bcef1fe54cc92785ef088bddb`. Il codice (`bzd/v25.py`) si rifiuta di partire se lo SHA non è scritto qui, e la parte storica gira una volta sola.

## Perché
Chiesto dall'utente il 15 dicembre 2026, dopo che i book in dollari canadesi di Kraken si sono rotti il 20–21 novembre 2026. L'esplorazione dello stesso giorno (`docs/wiki/arbitraggio.md`) ha mostrato che i book in valuta locale di Kraken vengono a volte spazzati molto sotto il prezzo giusto da una grossa vendita a mercato, quasi sempre per meno di un minuto: chi vede il divario dopo arriva tardi, solo un ordine già fermo nel book può prenderlo.

## Cosa è già stato visto
La lista dei giorni e delle coppie con il minimo giornaliero lontano dal giusto (3, 5, 10, 20%), il volume passato a più del 5% dalla mediana oraria della coppia in 19 di quei giorni, e l'episodio CAD nei dettagli. Nessuna esecuzione a distanza fissa, nessun guadagno, nessun prezzo giusto al minuto. Per questo la parte storica è **esplorativa a regole fisse**: conferma o smentisce, ma la decisione la prende la prova sui dati futuri.

## Le regole
- **Universo:** su Kraken, BTC, ETH, SOL e XRP in CAD, EUR, GBP, AUD, CHF, JPY; USD in CAD, CHF, JPY; EUR, GBP, AUD in USD; USDT e USDC in CAD, EUR, GBP, AUD, CHF, JPY. Tutte le coppie che Kraken quota.
- **Prezzo giusto:** per le monete, la chiusura al minuto su Binance per il cambio vero del giorno prima; per valute e stablecoin, il cambio vero del giorno prima.
- **Ordine:** un acquisto fermo per coppia a giusto × (1 − k), aggiornato ogni minuto, da 1.000 dollari. Si esegue solo se una contrattazione di Kraken passa **sotto** il suo prezzo, e al massimo per il volume passato sotto in quel minuto. Torna nel book 60 minuti dopo un'esecuzione.
- **Uscita:** il bene comprato vale il giusto del minuto dopo, meno i costi: 0,25% maker, 0,40% taker più 0,10% di slittamento per vendere sul book in dollari, 0,40% per ricomprare la valuta locale. In tutto 1,15%.
- **k:** 5% è quello giudicato; 3, 10 e 20% solo descrittivi.

## Le ipotesi (storico, 1 gennaio 2025 – 30 novembre 2026)
- **H1:** a k = 5% il guadagno netto per esecuzione, in media per coppia-giorno, è maggiore di zero (t-test a una coda, alpha 0,05), anche senza le coppie-giorno CAD del 20–21 novembre 2026.
- **H2:** a k = 5%, senza l'episodio CAD, il guadagno netto diviso il capitale (1.000 dollari per coppia) supera il 4% l'anno, più o meno il T-bill del periodo.

## La prova sui dati futuri
La stessa regola sulla carta, letta dal servizio degli arbitraggi con tutte le contrattazioni pubbliche di Kraken. Sguardi: 30 giugno 2027, informativo solo con almeno 10 esecuzioni; giudizio finale il 31 dicembre 2027. Regge se il guadagno netto l'anno sul capitale supera il T-bill con almeno 10 esecuzioni: allora un bot vero diventa una possibilità, solo con una decisione esplicita dell'utente sull'importo.

## Nota sulla data
Il campo `frozen_on` di `config/setups_v25.json` dice 2026-12-16 per errore: la configurazione è stata scritta e congelata il 15 dicembre 2026, prima della parte storica (fatta la sera stessa). Il campo resta com'è perché cambiarlo cambierebbe lo SHA. La prova sui dati futuri conta dal 16 dicembre 2026, il primo giorno intero dopo l'avvio del servizio.
