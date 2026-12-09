---
title: Sentiment
kind: calcolo
status: non validato, in corso
brief: Paura ed euforia: storico da Fear & Greed e COT, il conteggio di parole sui testi dal 4 novembre 2026 e, dal 9 dicembre 2026, la lettura di Haiku testo per testo.
code: bzd/sentiment.py#market_view, bzd/lettore.py#classify, bzd/lettore.py#leggi, bzd/lettore.py#verifica, bzd/lettore.py#indice, bzd/lettore.py#recent, bzd/sentiment.py#gauge, bzd/sentiment.py#count_days, bzd/thermo.py#FEAR, bzd/thermo.py#GREED, bzd/snapshot.py#sentiment_part
data: data/sentiment
feeds: zone, app
tab: sentiment
---
## In breve
Due letture diverse:
- **Storico**: sulle cripto l'indice Fear & Greed; sugli altri mercati le posizioni degli speculatori nel COT e la calma dell'indice di volatilità, ognuno come percentile del proprio passato. Gli estremi si vedono sul grafico del prezzo.
- **Haiku**: ogni 12 ore (alle 00:20 e alle 12:20 UTC) il timer `bzd-lettore` fa leggere a Haiku i testi nuovi (`bzd/lettore.py#leggi`): per ognuno il tema (cripto, azioni, oro, petrolio, valute, bond, macro) e il tono (paura, neutro, euforia, non pertinente). L'app mostra la quota di paura ed euforia degli ultimi 7 giorni (`bzd/lettore.py#recent`). Sulle 100 [[etichette]] fatte a mano è d'accordo il 56% delle volte contro il 37% del conteggio di parole (`bzd/lettore.py#verifica`, `data/sentiment/verifica_modello.json`); il testo delle istruzioni è stato aggiustato una volta guardando quelle etichette, quindi il 56% è un po' ottimista. Circa 5 centesimi al giorno: Bluesky dà oltre l'80% dei testi, quindi a ogni giro se ne leggono 150 a caso (`bzd/lettore.py#leggi`).
- **Parole**: quante parole di paura (`bzd/thermo.py#FEAR`) e di euforia (`bzd/thermo.py#GREED`) ci sono nei testi delle ultime 24 ore, per tema. Sotto 10 segnali vale «pochi segnali».

## Quanto fidarsi
Il conteggio di parole è grezzo: sui bond «rally» conta come euforia anche quando vuol dire solo rendimenti in calo. Le 100 [[etichette]] servono a misurare se legge i testi come una persona. Nessun test su cosa succede dopo un estremo.
