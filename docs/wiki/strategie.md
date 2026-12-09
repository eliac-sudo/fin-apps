---
title: Strategie
kind: uscita
status: nell'app dal 9 dicembre 2026, nel Laboratorio; dati ricalcolati ogni 10 minuti, gratis
brief: Le due famiglie che hanno retto nei test, funding e monete nuove, con i dati di oggi, e il calendario delle prove sui dati futuri. Informazione, non segnali.
code: bzd/strategie.py#funding, bzd/strategie.py#listings, bzd/strategie.py#hl_new, bzd/strategie.py#us_stocks, bzd/strategie.py#view
data: data/raw/hl_ctx_main, data/raw/hl_ctx_xyz, data/hist/macro, data/v16
feeds: app
fresh: 10 minuti
---
## Come funziona
`bzd/strategie.py#funding` calcola il funding annuo degli ultimi 7 giorni e delle ultime 24 ore su BTC ed ETH, da Hyperliquid (gli snapshot del recorder) e Binance (API pubblica), e la media dei perpetui di azioni ed ETF USA di Hyperliquid, contro i T-bill ([[v14]], [[v15]], [[v16]]). `bzd/strategie.py#listings` elenca i perpetui di monete quotati negli ultimi 60 giorni su Binance, Bybit e Hyperliquid, solo nomi e date, così le prove di [[v19]], [[v22]], [[v23]] e [[v24]] restano non viste. L'[[app]] lo mostra nella scheda Strategie, nel menu «Altro», con il calendario delle prove sui dati futuri.

## Scelta dell'utente
L'app deve informare, non segnalare operazioni (9 dicembre 2026): la pagina non dice quando aprire o chiudere.
