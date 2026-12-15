---
title: Stretti e GSCPI
kind: fonte
status: dal 16 dicembre 2026, ogni 6 ore (timer bzd-stretti), gratis; test v26 storico non regge, prova sui dati futuri sulla carta
brief: Le navi che passano ogni giorno nei 28 stretti di PortWatch dal 2019, e l'indice mensile della Fed di New York sulla pressione delle catene di fornitura. Mostrati nella scheda MAP; il test v26 guarda se le crisi negli stretti anticipano le azioni degli armatori.
code: bzd/stretti.py#update_transits, bzd/stretti.py#update_gscpi, bzd/stretti.py#summary, bzd/stretti.py#view, bzd/xls.py#sheets, bzd/v26.py#events, bzd/v26.py#judge, bzd/v26.py#registra, bzd/v26.py#futuro
data: data/stretti
feeds: mappa
fresh: 6 ore
---
## Cosa legge
- **Transiti:** `bzd/stretti.py#update_transits` legge dal servizio pubblico `Daily_Chokepoints_Data` di IMF PortWatch (ArcGIS, senza chiave) le navi passate al giorno in 28 stretti dal 1° gennaio 2019, in tutto e per petroliere, container e rinfuse. La prima volta sono circa 81.000 righe (un minuto e mezzo); poi rilegge solo gli ultimi 10 giorni, perché PortWatch corregge i giorni recenti. Circa 4 giorni di ritardo.
- **GSCPI:** `bzd/stretti.py#update_gscpi` scarica il file mensile della Fed di New York (dal 1998). È un vecchio Excel (.xls), che pandas non legge senza librerie in più: lo legge `bzd/xls.py#sheets`, un piccolo lettore scritto apposta, senza installare niente.
- Tutto in `data/stretti/` (`transiti.json`, `gscpi.json`), scritto dal timer `bzd-stretti` ogni 6 ore; l'app legge solo i file.

## Cosa mostra
Nella scheda [[mappa]]: per 12 stretti, le navi al giorno dell'ultima settimana contro i 90 giorni che finiscono una settimana prima e contro un anno fa, il mix per tipo e l'ultimo anno settimana per settimana. In rosso e in cima un calo recente (almeno −20% sui 3 mesi prima) o una crisi in corso (almeno −30% sull'anno prima). Sotto, il GSCPI degli ultimi 10 anni. Al 13 dicembre 2026: Hormuz −93% sull'anno (4 navi al giorno), Bosforo −49%.

UKMTO e gli avvisi NGA alle navi non si leggono: rispondono 403 o con una pagina di blocco ai programmi, e non li aggiriamo.

## Test v26
Pre-registrato il 15 dicembre 2026 (`docs/PREREGISTRAZIONE_v26.md`). Un evento è un calo del 20% delle navi in 7 giorni rispetto ai 90 giorni prima, in Hormuz, Bab el-Mandeb, Suez, Panama, Malacca o Bosforo; si conosce 7 giorni dopo; poi 28 giorni del paniere di armatori dello stretto contro SPY.

Storico (2019–2026, esplorativo, `docs/V26_STORICO.md`): 31 eventi, +5,3% in media contro SPY (H1 regge, p 0,019), ma un giorno qualunque dello stesso stretto dà già +3,7% (H2 non regge, p 0,25). **Non regge:** gli armatori sono andati forte dal 2019 in generale, non dopo le crisi. Molti eventi cadono a Natale e Capodanno, cioè sono feste e non crisi: un limite della regola, scritto prima e non corretto dopo.

Prova sui dati futuri, sulla carta: la stessa regola sui nuovi giorni di PortWatch, e un evento di notizie (almeno 3 nuovi fatti gravi in un luogo in 24 ore) con il paniere 7 giorni contro SPY. Il registro è in `data/v26`; sguardi il 30 giugno e il 31 dicembre 2027 (`python -m bzd.v26 futuro`). Anche se reggesse, resta informazione per la scheda MAP, mai un segnale.
