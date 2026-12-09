# Pre-registrazione v13: lo strangle del bot dopo un crollo di BTC

Scritta il 9 dicembre 2026, prima di calcolare qualunque risultato: finora sono stati contati solo i lunedì interessati (31 con un crollo oltre 3σ nei 7 giorni prima, su 411 con catena). Configurazione: `config/setups_v13.json`, SHA-256 `60ff8cc63760b3a3e688cdb2edff4d48fc5a162c0515d13d0c67f353818681cd`. Lo script (`scripts/research/vol_backtest5.py`) si rifiuta di partire se lo SHA non è scritto qui, e gira una volta sola.

## La domanda
Il bot vende ogni lunedì lo strangle BTC 25 delta coperto (DH2m, `docs/BOT_DERIBIT.md`). Le settimane subito dopo un crollo di BTC oltre 3σ rendono diversamente dalle altre?

## Perché
Due risultati tirano in direzioni opposte. v12: dopo un crollo oltre 3σ il prezzo continua a scendere per 5 giorni, e uno strangle venduto lì potrebbe soffrire. Il test dei filtri del 24 novembre: le settimane con volatilità implicita alta hanno reso di più a chi vende (F3, t −1,7), ma lo si è visto a posteriori. Il test è quindi a due code.

## Le regole
- **Operazioni:** le entrate DH2m su BTC esattamente come nella seconda prova (`scripts/research/vol_backtest2.py`), con gli stessi costi e lo stesso funding, risultato in % del nozionale.
- **Crollo:** un giorno UTC con rendimento sotto −3 volte la σ dei 30 giorni prima, come in v12.
- **Gruppo A:** le entrate con un crollo nei 7 giorni prima del lunedì. **Gruppo B:** tutte le altre.
- **Test:** differenza delle medie A − B, con il t della terza prova (varianze divise per n/4, perché le entrate si sovrappongono circa 4 volte). Due code.

## Cosa conta come risultato
- t ≤ −2: dopo un crollo conviene stare fermi. È una candidata da provare sui dati futuri prima di toccare il bot.
- t ≥ 2: dopo un crollo si vende meglio. È una candidata; mai aumentare la dimensione senza una prova sui dati futuri.
- Altrimenti il bot resta com'è e continua a vendere ogni settimana.

Solo descrittivo: la stessa cosa con −2σ, l'entrata peggiore e il 5% peggiore per gruppo, le entrate di A anno per anno.
