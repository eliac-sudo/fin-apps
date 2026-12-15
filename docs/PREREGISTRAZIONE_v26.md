# Pre-registrazione v26: stretti in crisi e azioni degli armatori

Scritta il 15 dicembre 2026 (sera, UTC), prima di calcolare qualsiasi episodio o rendimento. Configurazione: `config/setups_v26.json`, SHA-256 `1b3efb25d2c06f07ddd6807beeea095c97d77e451cb59cfb599041d5b8c153fd`. Il codice (`bzd/v26.py`) si rifiuta di partire se lo SHA non è scritto qui, e la parte storica gira una volta sola.

## Perché
Chiesto dall'utente il 15 dicembre 2026 ("cerchiamo altre teorie da testare"), dopo che le notizie della mappa hanno avuto un peso e le merci coinvolte. La domanda: quando in uno stretto importante passano meno navi, o le notizie riportano fatti gravi lì, le azioni degli armatori che portano quelle merci fanno meglio del mercato nelle settimane dopo?

## Cosa è già stato visto
Solo la data di inizio e di fine delle serie Yahoo qui sotto, senza prezzi né rendimenti, e il numero di righe e le date della serie giornaliera degli stretti di PortWatch, senza episodi né livelli. C'è però la conoscenza generale dei grandi episodi: COVID 2020, siccità di Panama 2023, attacchi nel Mar Rosso da novembre 2023, guerra di Hormuz 2026, e il fatto che le azioni delle compagnie di container salirono tra dicembre 2023 e gennaio 2024. Per questo la parte storica è **esplorativa a regole fisse**: la decisione la prende la prova sui dati futuri.

## Le regole
- **Panieri** (pesi uguali, solo i titoli con prezzo all'entrata e all'uscita): petroliere FRO, DHT, INSW; container Maersk, Hapag-Lloyd, ZIM; rinfuse SBLK, GNK, BDRY. Confronto: SPY.
- **Stretti e panieri:** Hormuz → petroliere; Bab el-Mandeb, Suez, Panama, Malacca → container; Bosforo → rinfuse.
- **Evento dai transiti:** la media delle navi degli ultimi 7 giorni è al massimo l'80% della media dei 90 giorni che finiscono una settimana prima; quella media è almeno 10 navi al giorno; nessun altro evento nello stesso stretto nei 120 giorni prima.
- **Tempi:** PortWatch esce con circa 4 giorni di ritardo, quindi l'evento si conosce 7 giorni dopo. Entrata alla prima chiusura da quel giorno, uscita alla prima chiusura da 28 giorni dopo.
- **Risultato:** rendimento del paniere meno quello di SPY tra le stesse date.

## Le ipotesi (storico, eventi dall'8 aprile 2019 al 1° novembre 2026)
- **H1:** il risultato medio degli eventi è maggiore di zero (t-test a una coda, alpha 0,05). Servono almeno 6 eventi, altrimenti non è giudicabile.
- **H2:** il risultato medio degli eventi supera quello di 10.000 gruppi casuali della stessa grandezza, con date prese tra tutti i giorni possibili dello stesso stretto e paniere (p < 0,05, seme 26).
- La teoria regge sullo storico solo se reggono H1 e H2.
- **Solo descrittivi:** orizzonti a 5 e 60 giorni; soglie 0,70 e 0,90; tutti e tre i panieri e il Brent per ogni evento; risultati per stretto; elenco degli eventi.

## La prova sui dati futuri
- **Transiti:** la stessa regola sui giorni di PortWatch dopo il 15 dicembre 2026.
- **Notizie:** almeno 3 nuovi fatti gravi nello stesso luogo in 24 ore, nessun altro evento lì nei 7 giorni prima. Luoghi e panieri: Hormuz → petroliere; Mar Rosso, Suez, Panama, Malacca, Taiwan → container; Bosforo e Mar Nero → rinfuse. Entrata alla prima chiusura dal giorno dopo, uscita alla prima chiusura da 7 giorni dopo, risultato contro SPY.
- **Registro:** `python -m bzd.v26 registra` ogni 6 ore (timer `bzd-stretti`) salva i fatti gravi e gli eventi in `data/v26/`.
- **Sguardi:** 30 giugno 2027, solo informativo e solo per le parti con almeno 10 eventi; 31 dicembre 2027 finale.
- **Decisione:** una parte regge se il risultato medio è maggiore di zero con p < 0,05 a una coda e almeno 10 eventi. Anche allora è informazione per la scheda MAP, mai un segnale di trading.
