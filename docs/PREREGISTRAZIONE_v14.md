# Pre-registrazione v14: il funding dei perpetui cripto

Scritta il 9 dicembre 2026, prima di calcolare qualunque rendimento: finora sono state guardate solo la fonte e la frequenza dei dati (funding Binance ogni 8 ore dal 2019, Hyperliquid ogni ora dal 2023). Configurazione: `config/setups_v14.json`, SHA-256 `ad7fbe3b85a748300a16719581732604ae77073bf6aea011669e8d66f6075767`. Il codice (`bzd/v14.py`) si rifiuta di partire se lo SHA non è scritto qui, e gira una volta sola.

## La domanda
1. Incassare il funding (comprare spot e vendere il perpetuo con lo stesso importo, senza rischio di direzione) rende più dei T-bill?
2. Dopo un funding molto negativo, cioè quando troppi sono short, il prezzo nelle 24 ore dopo sale più del normale?

## Perché
Chi è long a leva sui perpetui paga il funding a chi è short. Se i retail amano la leva al rialzo, il funding è un premio che si può incassare senza scommettere sulla direzione (PERP3, 2026). Il funding estremo negativo segnala short affollati: un lavoro del 2026 trova +0,5% a 24 ore su BTC, ma con gli stessi dati Binance che abbiamo noi. Per questo su BTC è solo una replica, e il test vero si fa su ETH, che il lavoro non usa.

## Le regole
**H1, cash and carry:** BTC ed ETH, metà capitale ciascuno, sempre aperto. A ogni regolamento lo short incassa il funding, o lo paga se è negativo. Il capitale è il nozionale più il 25% di margine sul perpetuo. Costi: lo 0,2% del nozionale l'anno. Misura: rendimento mensile sul capitale meno il T-bill a 3 mesi dello stesso mese.

**H2, funding molto negativo:** ETH. Evento: un funding sotto zero e sotto il 10° percentile dei 540 regolamenti precedenti (180 giorni). Long al prezzo del regolamento, uscita 24 ore dopo, un trade alla volta. Misura: rendimento a 24 ore meno il rendimento medio a 24 ore da tutti i regolamenti. Lo 0,1% di costi è riportato a parte.

## Il test
t-test a una coda per ciascuna; correzione di Holm sulle due, alpha 0,05. Sotto 30 eventi: «non informativa».

Solo come descrizione: per H1 il rendimento anno per anno, il mese peggiore, il calo massimo, BTC ed ETH da soli e il funding di Hyperliquid dal 2023; per H2 BTC come replica del lavoro, le altre 7 monete insieme e lo specchio (funding molto positivo, poi short).

## Cosa conta come risultato
Se H1 regge, è una candidata per una seconda gamba accanto al bot, da provare sulla carta prima di metterci soldi. Il rischio vero del cash and carry non è nel funding ma nell'exchange (FTX) e nella liquidazione dello short in un rialzo violento se il margine è poco: il test non lo misura. Se H2 regge, è un segnale da provare sui dati futuri.
