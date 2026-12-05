# Pre-registrazione v11: copiare gli acquisti dei deputati USA

Scritta il 5 dicembre 2026, prima di calcolare qualunque rendimento. Configurazione: `config/setups_v11.json`, SHA-256 `aace693b80c4f75f2fcfb98c24b61817d480a476b891db5fd459fd8350c3abe7`. Il codice (`bzd/v11.py`) si rifiuta di partire se lo SHA non è scritto qui, e gira una volta sola.

## La domanda
Comprare le azioni che i deputati USA dichiarano di aver comprato, il giorno dopo che la dichiarazione diventa pubblica, rende più dell'S&P 500? E rende di più se si copiano solo i più bravi dell'anno prima, o solo i leader della Camera?

## Perché
L'utente pensa che seguire i politici più bravi, come Nancy Pelosi, possa funzionare. Gli studi dicono che in media dopo lo STOCK Act del 2012 i deputati non battono il mercato (Belmont e altri 2022; Chen e Sacerdote 2026), ma che i leader lo battono dopo essere diventati leader (Wei e Zhou 2025, NBER 34524). Le classifiche annuali (Unusual Whales, Quiver) mostrano ogni anno qualcuno molto sopra il mercato, ma non dicono se chi vince un anno vince anche il successivo, e misurano dalla data dell'operazione, non da quando la si può copiare.

## Dati
- I rapporti delle operazioni (Periodic Transaction Report) della Camera, dall'archivio gratuito del Clerk, dal 2014 al 2026. Solo quelli compilati online (circa il 75%), che hanno testo; quelli su carta sono immagini scansionate e restano fuori. Il Senato resta fuori: non ha un archivio scaricabile.
- Il lettore (`bzd/congress.py`) prende le righe con un ticker: titolo, tipo, acquisto o vendita, date, fascia di importo, descrizione.
- Prezzi giornalieri corretti per i dividendi da Yahoo. I titoli tolti dalla borsa spesso non ci sono: quegli acquisti restano fuori e il resoconto dice quanti sono. È un limite: toglie soprattutto titoli andati male, quindi può far sembrare i deputati migliori di come sono.

## Le regole
- **Cosa si copia:** gli acquisti di azioni, e gli acquisti di opzioni call contati come acquisto del titolo sottostante (Pelosi compra soprattutto call). Restano fuori fondi, obbligazioni, put, vendite e scambi. Un evento per deputato, ticker e data di deposito.
- **Quando:** alla chiusura del primo giorno di borsa dopo la data di deposito del rapporto, il primo giorno in cui chiunque poteva copiarlo. Non dalla data dell'operazione, che arriva fino a 45 giorni prima.
- **Per quanto:** 126 giorni di borsa, circa 6 mesi. Anche 1 e 3 mesi, solo come descrizione.
- **Rispetto a cosa:** SPY negli stessi giorni, al netto dello 0,1% di costi.

## Le tre ipotesi
| | Gruppo | Regola |
|---|---|---|
| H1 | Tutti i deputati | ogni acquisto |
| H2 | I 10 migliori dell'anno prima | ogni anno dal 2015 si ordinano i deputati per il risultato medio dei loro acquisti depositati l'anno prima, misurato fino all'ultimo giorno di borsa di quell'anno (quindi noto il 1° gennaio), con almeno 5 acquisti; si copiano i primi 10 per tutto l'anno |
| H3 | I leader, mentre lo sono | Speaker, capi della maggioranza e della minoranza, whip, presidenti di conferenza e caucus, con le date scritte nella configurazione (Pelosi fino al 3 gennaio 2023) |

## Il test
- Media per mese di deposito dei risultati a 6 mesi; t-test a una coda (ipotesi nulla: media ≤ 0).
- Correzione di Holm sulle tre ipotesi, alpha 0,05. Sotto 30 acquisti: «non informativa».
- Solo come descrizione: quante volte si batte SPY, i risultati a 1 e 3 mesi, la media pesata per fascia di importo, Pelosi in tutti gli anni, e chi sono i 10 migliori anno per anno.

## Cosa conta come risultato
«Supportata» se il p passa la soglia di Holm. Anche allora non diventa un bot: prima servirebbe una prova sulla carta sui rapporti che arrivano da adesso, come la copia dei trader di Hyperliquid (v9).
