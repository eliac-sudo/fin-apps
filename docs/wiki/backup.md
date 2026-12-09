---
title: Backup dei dati
kind: uscita
status: ogni notte sul server; link per scaricarlo dall'app, promemoria la domenica
brief: L'archivio di data/ fatto ogni notte, scaricabile dall'app su Tailscale, con un promemoria settimanale su Telegram.
code: bzd/backup_link.py#latest, bzd/backup_link.py#message, bzd/backup_link.py#main
data: data
feeds: app, alert-telegram
---
## Come funziona
Ogni notte alle 03:30 UTC `scripts/backup.sh` mette tutta la cartella `data/` in un archivio (circa 2 GB) e tiene gli ultimi 3 sul server. L'[[app]] serve il più recente all'indirizzo `/backup/ultimo`; l'app si apre solo su Tailscale, quindi il link funziona solo dai dispositivi dell'utente. La domenica `bzd/backup_link.py#main` manda su Telegram il link per scaricarlo ([[alert-telegram]]).

## Quanto fidarsi
Una copia fuori dal server esiste solo se l'utente la scarica. Il codice è su GitHub; `.env` (le chiavi) non è nell'archivio e va tenuto nel gestore di password.
