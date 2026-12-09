# Pre-registrazione v19: short sui perpetui appena quotati su Hyperliquid

Scritta il 9 dicembre 2026, prima di calcolare qualsiasi rendimento. Configurazione: `config/setups_v19.json`, SHA-256 `b34896a2eeedfe5535de45099fdedd730d6fb1a4a86d809a3e901bef5c00a300`. Il codice (`bzd/v19.py`) si rifiuta di partire se lo SHA non è scritto qui, e gira una volta sola. Nasce dall'idea 1 di `docs/RICERCA_MERCATI_NUOVI.md`.

## La regola
Per ogni perpetuo quotato su Hyperliquid tra gennaio 2024 e ottobre 2026 (anche quelli poi chiusi, BTC escluso): due giorni dopo la quotazione (il primo giorno pieno si salta) short sulla moneta nuova e long su BTC con lo stesso importo, per 30 giorni. Il funding si incassa e si paga ora per ora; costi 0,2%. Capitale = importo; la perdita si ferma al −100% (liquidazione).

## Il test
Media per mese di quotazione, t-test a una coda (ipotesi nulla: media ≤ 0), alpha 0,05; sotto 12 mesi «non informativa».

## Cosa conta come risultato
Se regge serve una prova sui dati futuri. Il test non misura quanto costa davvero prendere in prestito una moneta appena quotata, né i mercati con poca liquidità nei primi giorni.
