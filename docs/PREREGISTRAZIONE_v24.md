# Pre-registrazione v24: le code dello short sulle monete nuove

Scritta il 9 dicembre 2026, prima di guardare qualsiasi massimo giornaliero o percorso dei prezzi. Configurazione: `config/setups_v24.json`, SHA-256 `dce0600b56a682c9af3e31927972dc1ef077ff16a471d5c9a96b7055a4573da0`. Il codice (`bzd/v24.py`) si rifiuta di partire se lo SHA non è scritto qui, e gira una volta sola.

## Perché
Lo short sulle monete appena quotate ha retto su Hyperliquid (v19), Binance (v22) e Bybit (v23). Le perdite vengono dalle monete che salgono molto. In più v22 e v23 guardavano solo il prezzo di ingresso e quello di uscita: una moneta raddoppiata a metà dei 30 giorni e poi scesa contava come guadagno, mentre uno short vero a leva 1 sarebbe stato liquidato. I risultati complessivi e le liquidazioni di v22 e v23 sono già stati visti; i massimi giornalieri no.

## Le regole
Gli stessi eventi di v22 (Binance) e v23 H1 (Bybit), 2021–2026, ora seguiti giorno per giorno con il massimo di ogni candela:
- **Liquidazione:** short a leva 1, perso tutto se la moneta arriva a +90% dall'ingresso.
- **Stop:** se la moneta arriva al livello, lo short si chiude lì (0,5% di slittamento), o all'apertura se apre già sopra; il long su BTC si chiude all'apertura del giorno dopo.

## Le ipotesi
- **H1:** con le liquidazioni vere la regola guadagna ancora (media per mese maggiore di zero).
- **H2:** uno stop a +25% migliora il risultato rispetto a nessuno stop, sugli stessi eventi.
- **H3:** uno stop a +50% lo migliora.
- **H4:** entrare al quinto giorno invece che al secondo lo migliora.

Ogni ipotesi è provata su Bybit e su Binance separatamente, con Holm su H1–H4 dentro ogni exchange, alpha 0,05. Regge solo se regge su tutti e due.

## Cosa conta come risultato
Se H1 non regge, le prove sui dati futuri (v19, v22, v23) misurano una regola che a leva 1 non si potrebbe fare così: andranno lette con le liquidazioni vere. Se uno stop o l'ingresso ritardato reggono su tutti e due gli exchange, la variante va in prova sui dati futuri accanto a v22 e v23.
