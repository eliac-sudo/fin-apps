---
title: MAP
kind: uscita
status: nell'app dal 15 dicembre 2026, nel Laboratorio; dati letti ogni 3 ore, gratis
brief: Il commercio via mare su una mappa del mondo: navi e tonnellate nei porti di ogni paese contro un anno fa, rotte principali, stretti, eventi che toccano i porti, le notizie su attacchi, blocchi, dazi e scioperi, e quanto costa il trasporto. Informazione, non segnali.
code: bzd/mappa.py#ports, bzd/mappa.py#chokepoints, bzd/mappa.py#disruptions, bzd/mappa.py#transport, bzd/mappa.py#news, bzd/mappa.py#view, bzd/jobs.py#trade_news_jobs, bzd/stretti.py#view, bzd/world110.json
data: bzd/world110.json
feeds: app
fresh: 3 ore
---
## Come funziona
`bzd/mappa.py#ports` legge da IMF PortWatch (servizio ArcGIS pubblico `Daily_Trade_Data_REG`, senza chiave) le navi arrivate nei porti di ogni paese e le tonnellate caricate e scaricate, per container, rinfuse secche e petroliere. Somma gli ultimi 30 giorni disponibili (PortWatch è indietro di circa 4 giorni) e li confronta con gli stessi giorni della settimana di un anno prima. Un paese ha la variazione solo se aveva almeno 60 arrivi di quel tipo nella finestra dell'anno prima, altrimenti è rumore. Le stime vengono dalle posizioni AIS e dal pescaggio delle navi: indicative, non dati doganali.

`bzd/mappa.py#chokepoints` prende i 28 stretti di PortWatch con le navi all'anno per tipo e le merci principali. I passaggi giorno per giorno (`Daily_Chokepoints_Data`) dal dicembre 2026 chiedono un token, quindi la mappa non dice se uno stretto è rallentato oggi. `bzd/mappa.py#disruptions` legge gli eventi naturali vicino ai porti degli ultimi 6 mesi (allerte GDACS nel database di PortWatch): non ci sono guerre, attacchi o scioperi.

Le rotte (`ROUTES`) sono disegnate a mano dalle mappe pubbliche (EIA, UNCTAD): dicono cosa passa dove, non il traffico di oggi. PortWatch a volte è lento o risponde 503: ogni lettura riprova 3 volte, e l'app mostra l'ultima vista buona mentre ne legge una nuova in background. `bzd/mappa.py#transport` legge da Yahoo un anno di prezzi di BDRY e BWET (future sui noli di rinfuse secche e petroliere) e di ZIM, Maersk e Hapag-Lloyd. I confini dei paesi in `bzd/world110.json` vengono da Natural Earth 1:110m (pubblico dominio), ridotti a un decimale.

L'[[app]] mostra tutto nella scheda MAP, nel Laboratorio, su una mappa WebGL fatta con MapLibre GL JS 5.24.1 (licenza BSD), copiata senza modifiche in `bzd/vendor` e servita dall'app stessa: nessun servizio esterno e nessuna mappa di base scaricata. Tre viste: 2D (all'avvio), rilievo (paesi alzati in proporzione alle tonnellate, inclinata) e globo; zoom, rotazione e inclinazione con mouse o dita. Grafica neon fissa (non segue il tema): oceano a puntini, confini luminosi, scie che corrono lungo le rotte, cornice HUD con le coordinate del cursore, globo che ruota piano quando non lo tocchi; stretti ed eventi recenti pulsano; l'animazione si ferma quando la scheda non è aperta. Se il browser non ha WebGL torna la mappa SVG. Nessun modello AI, nessun costo.

## Notizie
`bzd/mappa.py#news` legge dai file del [[recorder]] i titoli degli ultimi 4 giorni: tutti quelli dei siti di shipping (gCaptain, Splash247, Hellenic Shipping News, The Loadstar) e di 5 ricerche Google News (stretti, canali, porti e scioperi, dazi, noli), aggiunte il 15 dicembre 2026 (`bzd/jobs.py#trade_news_jobs`); dai feed generali dell'app (Reuters via Google News, OilPrice, WSJ, MarketWatch, Investing, ZeroHedge) solo quelli con una parola sul commercio. I feed di cripto restano fuori. Parole chiave nel titolo danno il tema (attacchi e blocchi, dazi e sanzioni, scioperi, meteo, code e deviazioni, noli) e il luogo (27 stretti, mari e porti, 48 paesi): niente modello, nessun costo, a volte sbagliano. Le nuove fonti non entrano nel [[sentiment]] né nel lettore Haiku (`bzd/texts.py#SKIP_JOBS`), quindi non costano. Dal 16 dicembre 2026, su richiesta dell'utente ("solo pertinenti, sulla mappa solo le davvero importanti e quali merci influenzano"), ogni titolo ha un peso (`bzd/mappa.py#level`): **grave** (attacchi, mine, sequestri, blocchi, chiusure, fermi, divieti di export, scioperi nei porti, limiti a un canale), **rilevante** (dazi in vigore, sanzioni, controlli all'export, code, deviazioni, tempeste, rischi), **contesto** (accordi, trattative, noli). I titoli che citano una guerra ma raccontano mercato, tribunali o una ripresa scendono a rilevante. Le notizie aziendali, di borsa, premi, rapporti settimanali e opinioni vengono scartate. Le merci (`bzd/mappa.py#goods`): petrolio, gas e GNL, cereali, container e manufatti, chip, metalli, farmaci. Vengono dalle parole del titolo; se il titolo non ne nomina, sono quelle che passano dal luogo (Hormuz: petrolio e gas; Taiwan: chip). I titoli quasi uguali entro 48 ore diventano un fatto solo, con tutte le fonti (`bzd/mappa.py#group`). Sulla mappa ci sono solo i fatti gravi, nel loro stretto o porto se lo nominano, altrimenti nel paese: cerchi viola bordati di bianco, grandi quanto i fatti, con le merci coinvolte. Il riquadro filtra per peso (di base gravi e rilevanti), merce, tema e luogo. L'app le rilegge ogni 15 minuti.

## Scelte
- Nome MAP scelto dall'utente (15 dicembre 2026).
- La mappa parte vista dall'alto, dritta e centrata sul mondo (richiesta dell'utente, 15 dicembre 2026).
- Notizie dalla sezione notizie dell'app, chieste dall'utente il 15 dicembre 2026.
- L'app deve informare, non segnalare operazioni: nessuno di questi dati è stato testato come segnale.
- Lasciati fuori per ora: l'indice dei noli container Drewry (blocca i download automatici), il GSCPI della Fed di New York (file Excel vecchio formato, serve un pacchetto in più), i passaggi negli stretti in tempo reale (aisstream.io, serve una chiave gratuita dell'utente), i flussi finanziari.

## Stretti giorno per giorno e GSCPI
Dal 16 dicembre 2026 la scheda mostra anche le navi al giorno nei 12 stretti principali e la pressione delle catene di fornitura della Fed di New York: vedi [[stretti]].
