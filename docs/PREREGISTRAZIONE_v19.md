# Pre-registrazione v19: short sui perpetui appena quotati su Hyperliquid

Scritta il 9 dicembre 2026, prima di calcolare qualsiasi rendimento. Configurazione: `config/setups_v19.json`, SHA-256 `b34896a2eeedfe5535de45099fdedd730d6fb1a4a86d809a3e901bef5c00a300`. Il codice (`bzd/v19.py`) si rifiuta di partire se lo SHA non è scritto qui, e gira una volta sola. Nasce dall'idea 1 di `docs/RICERCA_MERCATI_NUOVI.md`.

## La regola
Per ogni perpetuo quotato su Hyperliquid tra gennaio 2024 e ottobre 2026 (anche quelli poi chiusi, BTC escluso): due giorni dopo la quotazione (il primo giorno pieno si salta) short sulla moneta nuova e long su BTC con lo stesso importo, per 30 giorni. Il funding si incassa e si paga ora per ora; costi 0,2%. Capitale = importo; la perdita si ferma al −100% (liquidazione).

## Il test
Media per mese di quotazione, t-test a una coda (ipotesi nulla: media ≤ 0), alpha 0,05; sotto 12 mesi «non informativa».

## Cosa conta come risultato
Se regge serve una prova sui dati futuri. Il test non misura quanto costa davvero prendere in prestito una moneta appena quotata, né i mercati con poca liquidità nei primi giorni.

## Emendamento del 9 dicembre 2026: la prova sui dati futuri
Scritto dopo aver visto il risultato storico (regge, +14,5% a operazione), prima che esista qualsiasi quotazione del periodo di prova. Configurazione: `config/setups_v19_futuro.json`, SHA-256 `e262dd8804133866dbe91a9709dba5cc03cb5be8f5c696c042887287b0c937cd`. Solo sulla carta.

- **Cosa:** la stessa regola sulle monete quotate su Hyperliquid dal 10 dicembre 2026 in poi. L'elenco dei mercati viene anche dalle copie che il recorder salva ogni 15 minuti, così contano anche i mercati chiusi prima del giudizio.
- **Test:** media per mese di quotazione, t-test a una coda, alpha 0,05, solo operazioni con i 30 giorni finiti.
- **Quando:** un solo sguardo, il primo giorno dal 10 giugno 2027 in cui ci sono almeno 12 mesi con quotazioni. Nel 2026 Hyperliquid ha quotato circa una moneta al mese, quindi può volerci fino al 2028; se il 10 dicembre 2028 i mesi sono meno di 12, la prova si chiude come non informativa.
- **Prima del giudizio:** `python -m bzd.v19 stato` mostra solo quante quotazioni, operazioni finite e mesi ci sono, mai prezzi o rendimenti.
