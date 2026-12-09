# Pre-registrazione v18: due anomalie accademiche, dopo gli studi

Scritta il 9 dicembre 2026, prima di calcolare qualsiasi rendimento. Configurazione: `config/setups_v18.json`, SHA-256 `7ab74324e3858b7abb918f325832354232a8ceb82b383bb38e3d82348832a0de`. Il codice (`bzd/v18.py`) si rifiuta di partire se lo SHA non è scritto qui, e gira una volta sola.

## Perché
Il punto 2 chiesto dall'utente: strategie pubblicate e citate molto, provate sugli anni **dopo** quelli usati negli studi. Molte anomalie pubblicate si indeboliscono dopo la pubblicazione (McLean e Pontiff 2016): qui si guarda se queste due reggono ancora.

## H1, momentum di trend tra classi di asset (2010 – novembre 2026)
Moskowitz, Ooi e Pedersen (2012), dati fino al 2009. Ogni fine mese, per 16 ETF (azioni USA, piccole, estere ed emergenti, immobiliare, Treasury lunghi e medi, obbligazioni societarie e high yield, oro, argento, petrolio, materie prime, dollaro, euro, yen): long se l'ultimo anno è andato meglio dei T-bill, short se peggio. Il peso dà a ogni asset il 10% di volatilità, misurata sugli ultimi 3 mesi, fino a un massimo di 3 volte. Media dei rendimenti sopra i T-bill, costi 0,02% al mese. t-test a una coda sui mesi.

## H2, effetto di fine mese sull'S&P 500 (2006 – novembre 2026)
McConnell e Xu (2008), dati fino al 2005: quasi tutto il guadagno delle azioni arriva tra l'ultimo giorno di borsa del mese e i primi tre del mese dopo. Si confronta il rendimento medio di SPY in quei giorni con quello degli altri giorni, con un t-test di Welch a una coda.

## Il test
Holm su H1 e H2, alpha 0,05.

## Cosa conta come risultato
Un'anomalia che regge è un candidato: prima di un segnale nell'app o di soldi veri serve una prova sui dati futuri. Le strategie su ETF non contano tasse né il costo di prestito per gli short.
