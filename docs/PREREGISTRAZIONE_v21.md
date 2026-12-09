# Pre-registrazione v21: il fine settimana delle azioni su Hyperliquid, e il lunedì

Scritta il 9 dicembre 2026, prima di guardare i prezzi. Configurazione: `config/setups_v21.json`, SHA-256 `04b27b17f04f2ab7702d8442333c3e6974de2b460eb3082ff886523ea9983e85`. Il codice (`bzd/v21.py`) si rifiuta di partire se lo SHA non è scritto qui, e gira una volta sola. Nasce dall'idea 3 di `docs/RICERCA_MERCATI_NUOVI.md`.

## La domanda
Il perpetuo di un'azione su Hyperliquid si muove anche nel fine settimana. Se si è mosso di almeno il 2% (dalle 16:00 di New York dell'ultimo giorno alle 9:00 del giorno di riapertura), il titolo vero, dopo l'apertura del lunedì e fino alla chiusura, continua nella stessa direzione o torna indietro?

## Il test
Per ogni evento: il rendimento del titolo dall'apertura alla chiusura del lunedì, con il segno della mossa del fine settimana. Media per fine settimana, t-test a due code (positivo = continua, negativo = torna indietro), alpha 0,05; sotto 15 fine settimana «non informativa». Azioni ed ETF USA di v16; dati da maggio 2026 al 7 dicembre 2026.

## Cosa conta come risultato
In tutte e due le direzioni sarebbe un candidato per una regola del lunedì, da provare sui dati futuri. Pochi mesi di dati: il test ha poca potenza.
