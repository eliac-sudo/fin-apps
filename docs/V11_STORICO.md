# v11: copiare gli acquisti dei deputati USA, sulla storia

Eseguito una volta sola il 05/12/2026 con `python -m bzd.v11 storico --confirm`, sulla configurazione `config/setups_v11.json` (SHA-256 `aace693b80c4f75f2fcfb98c24b61817d480a476b891db5fd459fd8350c3abe7`) fissata prima in `docs/PREREGISTRAZIONE_v11.md`.

Dati: 4684 rapporti elettronici della Camera, 18404 acquisti copiabili di 213 deputati; 2227 acquisti (12%) senza prezzi su Yahoo (spesso titoli tolti dalla borsa) sono fuori.

Ogni acquisto è comprato alla chiusura del primo giorno di borsa dopo la pubblicazione del rapporto e tenuto 126 giorni di borsa (circa 6 mesi). Il risultato è la differenza con SPY negli stessi giorni, al netto dello 0,1% di costi.

| | Gruppo | Acquisti | Deputati | Medio a 6 mesi rispetto a SPY | Battono SPY | A 1 mese | A 3 mesi | Pesato per importo | p | Esito |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| H1 | Tutti i deputati | 15414 | 202 | −0,48% | 45% | −0,11% | −0,21% | +0,46% | 0,989 | non supportata |
| H2 | I 10 migliori dell'anno prima | 2813 | 49 | −0,13% | 46% | −0,20% | +0,29% | +2,61% | 0,832 | non supportata |
| H3 | I leader della Camera, mentre lo sono | 666 | 3 | +2,85% | 48% | −0,99% | −0,77% | +1,58% | 0,306 | non supportata |

## Nancy Pelosi (descrittivo, tutti gli anni)

64 acquisti con prezzi, di cui 17 su opzioni call contate come acquisto del titolo: in media +0,20% rispetto a SPY a 6 mesi, il 56% batte SPY.

## I migliori dell'anno prima, anno per anno

- 2015: Alan S. Lowenthal, David B. McKinley, David E. Price, Ed Whitfield, John D. Dingell, K. Michael Conaway, Katherine M. Clark, Michael G. Fitzpatrick, Raúl M. Grijalva, Richard L. Hanna
- 2016: Bill Flores, Bob Gibbs, Brad Ashford, David B. McKinley, Earl Blumenauer, John A. Yarmuth, Lamar Smith, Pete Sessions, Steve Chabot, Suzan K. DelBene
- 2017: Alan S. Lowenthal, David A. Trott, David E. Price, James French Hill, John A. Yarmuth, Kathy Castor, Lois Frankel, Mo Brooks, Randy Neugebauer, Thomas MacArthur
- 2018: Bob Gibbs, Carlos Mr Curbelo, David B. McKinley, E. Scott Rigell, Greg Gianforte, Lamar Smith, Michael K. Simpson, Pete Sessions, Thomas J. Rooney, Thomas MacArthur
- 2019: Bob Gibbs, Bradley S. Schneider, David E. Price, Dwight Evans, Ed Perlmutter, John A. Yarmuth, John Rutherford, Lloyd Doggett, Pete Sessions, Suzan K. DelBene
- 2020: Bradley S. Schneider, Dwight Evans, Gilbert Cisneros, John Rutherford, Josh Gottheimer, Justin Amash, Katherine M. Clark, Lamar Smith, Robert J. Wittman, Suzan K. DelBene
- 2021: Adam Kinzinger, Bob Gibbs, Donald Sternoff Beyer, Donna Shalala, Dwight Evans, Gilbert Cisneros, James R. Langevin, Nancy Pelosi, Roger W. Marshall, Susan A. Davis
- 2022: Aston Donald McEachin, Bob Gibbs, Deborah K. Ross, Earl Blumenauer, James E Hon Banks, John Curtis, Kevin Hern, Lloyd Doggett, Mo Brooks, Nancy Pelosi
- 2023: Donald Sternoff Beyer, John Rutherford, Kevin Hern, Lloyd Doggett, Lois Frankel, Marjorie Taylor Greene, Mark Dr Green, Robert J. Wittman, Steve Cohen, Zoe Lofgren
- 2024: Dan Newhouse, James French Hill, John Curtis, Jonathan Jackson, Josh Gottheimer, Kathy Manning, Mark Dr Green, Pete Sessions, Thomas H. Kean, William R. Keating
- 2025: Greg Landsman, Jared Moskowitz, Josh Gottheimer, Maria Elvira Salazar, Marjorie Taylor Mrs Greene, Morgan McGarvey, Pete Sessions, Robert E. Latta, Virginia Foxx, William R. Keating
- 2026: Bruce Westerman, Cleo Fields, Dan Newhouse, Dwight Evans, Gilbert Cisneros, Josh Gottheimer, Julie Johnson, Kelly Louise Morrison, Marjorie Taylor Greene, Thomas H. Kean
