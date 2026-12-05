---
title: Riassunto
kind: uscita
status: un lunedì ogni due settimane sul server, a pagamento entro il tetto
brief: Ogni due settimane un messaggio breve su cripto, azioni, credito (anche privato), bond e materie prime, con i grafici giornalieri di prezzo e RSI.
code: bzd/riassunto.py#due, bzd/riassunto.py#group_chat, bzd/alerts.py#group_membership, bzd/riassunto.py#context, bzd/riassunto.py#chart_rows, bzd/riassunto.py#draw, bzd/riassunto.py#check, bzd/riassunto.py#run, bzd/riassunto.py#format_telegram, bzd/riassunto.py#send_album
fresh: 14 giorni
---
## Come funziona
Dal 5 dicembre 2026 il timer `bzd-riassunto` lancia `python -m bzd.riassunto run --paga` ogni lunedì alle 07:00 UTC, e `bzd/riassunto.py#due` lo lascia andare avanti solo un lunedì ogni due settimane, a partire dal 14 dicembre 2026 (scelta dell'utente).
1. `bzd/riassunto.py#context` prende i dati dell'[[app]] come [[aisetups]] e aggiunge [[liquidita]], [[sentiment]] per gruppo, gli alert degli ultimi 4 giorni e le idee in bacheca. Supporti e resistenze sono tolti: su Telegram niente livelli ([[alert-telegram]]).
2. `bzd/riassunto.py#chart_rows` sceglie tre mercati per gruppo: BTC, ETH e SOL; S&P 500, Nasdaq ed Euro Stoxx 50; HYG, BKLN e BIZD (l'ETF delle BDC, aggiunto per seguire il credito privato); i Treasury a 10 e 30 anni e i Bund lunghi; oro, petrolio e rame (dal 5 dicembre 2026, su richiesta dell'utente).
3. `bzd/riassunto.py#draw` disegna un'immagine per gruppo con matplotlib: prezzo giornaliero degli ultimi 4 mesi sopra, RSI a 14 giorni sotto con le linee 30 e 70.
4. Haiku scrive un titolo, due frasi per gruppo e fino a tre cose da guardare. `bzd/riassunto.py#check` scarta la risposta se cita un numero che l'app non mostra o salta un gruppo; c'è un secondo tentativo.
5. `bzd/riassunto.py#send_album` manda il testo e poi i cinque grafici come album. Va al gruppo Telegram in cui il proprietario ha aggiunto il bot, e solo lì; senza gruppo, alla chat solita. `bzd/alerts.py#group_membership` registra il gruppo solo se a aggiungere il bot è la persona di `TELEGRAM_CHAT_ID`, e lo dimentica se il bot viene tolto. Il gruppo non riceve altro e i comandi scritti lì sono ignorati. Le prove (`run --paga --ora`, `invia`) arrivano solo al proprietario, a meno di `--gruppo`. Ogni giro resta nella cartella `riassunto` dei dati, con le immagini.

## Limiti
Descrive, non consiglia: niente livelli, niente operazioni, niente esiti dei test. Le cause dei movimenti non sono nei dati, quindi il modello non le racconta. Costo: pochi millesimi di dollaro a giro, dentro il tetto condiviso degli agenti.
