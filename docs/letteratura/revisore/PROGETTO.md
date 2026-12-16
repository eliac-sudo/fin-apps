# Il revisore statistico: come è fatto e perché

Scritto il 16 dicembre 2026, su richiesta dell'utente: raccogliere la letteratura statistica, leggerla, guardare come sono fatti i revisori automatici (articoli, GitHub, web) e decidere l'impostazione migliore, senza inventare nulla. L'elenco dei lavori con le citazioni controllate è in [CATALOGO.md](CATALOGO.md).

## Cosa abbiamo raccolto

- **57 lavori.** Ognuno ha titolo, autori, anno, rivista e DOI presi da OpenAlex, Crossref o arXiv, non a memoria. Due titoli cercati per nome davano il lavoro sbagliato: sono stati corretti cercandoli per DOI.
- **23 letti nel testo completo,** presi dalle pagine degli autori o da archivi aperti: Duke per Harvey, il sito di Bailey, Aarhus, Zurigo, arXiv, PLOS, OSF.
- **Gli altri letti solo nell'abstract o nella scheda.** SSRN, NBER, Wiley e altri editori rispondono 403 ai programmi, e non li aggiriamo. Da questi lavori non citiamo frasi.
- **36 citazioni, controllate parola per parola** sul testo con `python -m bzd.revisore_lit check`.
- **Formule verificate rifacendo gli esempi degli articoli:**

  | Formula | Esempio dell'articolo | Nostro calcolo |
  |---|---|---|
  | Sharpe probabilistico (Bailey e López de Prado 2012) | PSR 0,95; track record minimo 59,895 mesi | stessi valori, con il codice degli autori |
  | Sharpe deflazionato (Bailey e López de Prado 2014) | "90%" con 100 prove; soglia del 95% con 46 prove | 0,9004 e 0,9505 |
  | Fattore di Bayes minimo, exp(−Z²/2) (Harvey 2017) | 0,14 per Z = 2; 0,034 per t = 2,6 | 0,135 e 0,034 |

## Cosa dice la ricerca sui revisori automatici

1. **Domande precise funzionano, giudizi d'insieme no.**
   - Liu e Shah 2023: su 119 coppie (domanda chiusa, articolo) il modello ha l'86,6% di risposte giuste.
   - Nello stesso studio, nello scegliere il migliore fra due testi sbaglia 6 volte su 10.
   - Rispondere a una domanda mirata va meglio che "scrivere una recensione".
2. **Senza domande mirate i commenti sono generici.** MARG (D'Arcy e altri 2024) porta i commenti generici dal 60% al 29% dividendo il lavoro per tipo di commento.
3. **Un modello coglie circa un terzo di quello che nota un revisore umano.** La sovrapposizione è del 30,85% sulle riviste Nature e del 39,23% su ICLR (Liang e altri 2024), vicina a quella tra due umani. È utile come aiuto, non come giudice.
4. **Le citazioni a memoria sono inaffidabili.** Walters e Wilder 2023: il 18% delle citazioni di GPT-4 sono inventate, il 55% con GPT-3.5.
5. **Rare per frase, frequenti per documento.** Su memo finanziari scritti da agenti, solo l'1–2% delle affermazioni è smentito, ma il 37–41% dei memo ne contiene almeno una sbagliata (Gong e altri 2026). Quindi ogni numero va controllato.
6. **Il modello propone, il codice certifica.**
   - FinVerify (Guan e altri 2026) fa strutturare i dati al modello e fa verificare le regole al codice.
   - Ha tre esiti: accetta, rifiuta, si astiene quando mancano le prove.
   - La precisione delle affermazioni accettate sale dal 56,4% al 76,7%.
7. **Verificare con domande separate.** Chain-of-Verification (Dhuliawala e altri 2024) fa rispondere alle domande di controllo senza mostrare la bozza, così la bozza non le influenza.
8. **Ripetere e far rileggere aiuta poco e costa molto.** Il revisore di The AI Scientist (Lu e altri 2024) arriva al 70% di accuratezza con 5 riletture e 5 recensioni in parallelo, contro il 73% degli umani.
9. **Ricalcolare i p-value dai loro numeri trova errori veri.** Con statcheck (Nuijten e altri 2016), metà degli articoli di psicologia con test di significatività aveva almeno un p-value incoerente con la statistica e i gradi di libertà.

## L'impostazione scelta

Due livelli. Solo il primo decide; il secondo aggiunge obiezioni da leggere.

### Livello 1: controlli nel codice (gratis, `bzd/revisore.py`)

Rilegge tutti i risultati congelati (v1–v26 e le prove sui dati futuri) e calcola:

| Controllo | Da dove viene | Letto |
|---|---|---|
| Registro di tutte le ipotesi del programma; Holm al 5% e Benjamini-Hochberg-Yekutieli all'1% su tutte insieme, non dentro ogni test | Harvey, Liu e Zhu 2016; Holm 1979; Benjamini e Yekutieli 2001 | testo completo (HLZ) |
| Soglia t > 3 | Harvey, Liu e Zhu 2016 | testo completo |
| Ricalcolo di ogni p-value da t e n, con l'avviso se non torna | Nuijten e altri 2016 (statcheck) | testo completo |
| Fattore di Bayes minimo e p "bayesiano", con probabilità a priori scritte prima per ogni famiglia di idee | Harvey 2017 | testo completo |
| Sharpe probabilistico, track record minimo, Sharpe deflazionato con N = prove di tutto il programma | Bailey e López de Prado 2012 e 2014 | testo completo e codice degli autori |
| Bootstrap a blocchi stazionario per rendimenti dipendenti, con la lunghezza dei blocchi scelta in automatico | Politis e Romano 1994; Politis e White 2004 | solo abstract: si segue il codice di `arch` (sotto) |
| Quando un test ha scelto la migliore fra più varianti: test SPA e StepM | Hansen 2005; Romano e Wolf 2005; White 2000 | solo abstract: si segue `arch` |
| Probabilità di overfitting, dove abbiamo le serie di tutte le varianti | Bailey e altri 2017 | testo completo |
| Posizioni che si accavallano (v19, v22, v23 tengono 30 giorni): errori robusti o raggruppati per mese, numero effettivo di casi | Newey e West 1987; Hodrick 1992 | abstract |
| Eventi nello stesso giorno (v26): correlazione tra eventi | Kolari e Pynnönen 2010 | abstract |
| Test molto correlati (la stessa idea su tre exchange) contano come una famiglia, non come tre conferme | Arnott, Harvey e Markowitz 2019 | testo completo |
| Costi inclusi; regole ritoccate dopo un fallimento contate come test nuovo | Arnott, Harvey e Markowitz 2019 | testo completo |

**Esito per ogni ipotesi:** "regge", "con riserva" o "non più", con il motivo. Lo decide solo il codice.

**Test automatici:** i valori degli esempi degli articoli (0,9004, 0,95, 59,895, 0,135); rifacendo i conti è venuto fuori anche un refuso: Bailey e altri 2017 scrivono 12.780 combinazioni per S = 16, ma C(16,8) fa 12.870 entrano nella suite. Se una formula cambia, la suite fallisce.

**Per i test storici che hanno retto** (v9, v16, v19, v22, v23, O2 di v3, v4) servono le serie operazione per operazione, che oggi non sono salvate. Si rifanno i calcoli con le stesse regole congelate in modalità "revisione", che salva le serie e non tocca il verdetto ufficiale.

### Livello 2: l'agente a pagamento (dopo il livello 1)

**Cosa riceve.** Lavora "a libro chiuso": niente web durante la revisione. Riceve solo:
- la pre-registrazione;
- la configurazione;
- i risultati;
- il rapporto del livello 1;
- gli estratti della letteratura del catalogo, come documenti con le citazioni dell'API attive. Ogni frase citata torna con il testo esatto (`cited_text`) e il punto da cui viene.

**Cosa fa.** Risponde a una lista chiusa di circa 20 domande, prese dai 7 punti di Arnott, Harvey e Markowitz più i controlli della tabella sopra. Esempi:
- La pre-registrazione dice cosa era già stato visto?
- Il periodo è cambiato?
- Le varianti scartate sono contate?

Per ogni domanda la risposta è *ok*, *problema* o *non verificabile*, sempre con la citazione.

**Cosa scarta il codice, prima che il rapporto esca:**
- le frasi con numeri che non compaiono nei file o nel rapporto del livello 1;
- le citazioni che `bzd.revisore_lit` non trova nel testo;
- ogni *problema* che una seconda domanda separata, fatta senza la bozza, non conferma.

**Cosa non fa.**
- Non cambia verdetti e non propone strategie.
- Non cerca letteratura nuova. Quella si aggiunge solo passando da OpenAlex, Crossref o arXiv e dal controllo delle citazioni; l'eventuale agente quant futuro userà la stessa porta.

**Modello: Haiku 5.5 ovunque per ora** (decisione dell'utente, 16 dicembre 2026: «usiamo solo Haiku ovunque per ora», dopo aver visto che Opus su 26 test costava circa 10 $). Si passa a un modello più grande solo se le revisioni di Haiku risultano generiche o sbagliate, e solo con un nuovo via. Gli estratti della letteratura vanno in cache.

**Costo stimato**, da misurare con il conteggio dei token prima di partire. Con Haiku 5.5 (0,10 $ per milione in entrata, 0,50 $ in uscita) i 26 test costano circa 0,25 $ in tutto. La tabella sotto è la stima fatta all'inizio con Opus:

| Voce | Stima |
|---|---|
| Input per test | circa 30.000 token: pre-registrazione, configurazione, risultati (1–15k), rapporto, estratti in cache |
| Output con ragionamento | circa 10.000 token |
| Prezzi Opus 5.5 | 4 $ per milione in entrata, 20 $ in uscita |
| Un test, con la seconda verifica | circa 0,4 $ |
| I 26 test esistenti, una volta | circa 10 $; circa 5 $ in batch |
| Dopo | solo i test nuovi e i giudizi sui dati futuri, pochi centesimi al mese |

Serve il via dell'utente e un tetto, come per l'analista.

## Software su GitHub usato come riferimento

| Software | Cosa offre | Come lo usiamo |
|---|---|---|
| [bashtage/arch](https://github.com/bashtage/arch) (licenza NCSA, 1.700+ stelle) | SPA, StepM e Model Confidence Set in `arch/bootstrap/multiple_comparison.py`; bootstrap stazionario e a blocchi circolari; lunghezza dei blocchi automatica | Non si può installare (pip è negato). Lo usiamo come riferimento da riscrivere con numpy e scipy, citandolo. La licenza lo permette |
| [MicheleNuijten/statcheck](https://github.com/MicheleNuijten/statcheck) | Ricalcola i p-value dai numeri riportati | Idea ripresa nel livello 1 |
| [esvhd/pypbo](https://github.com/esvhd/pypbo) | Probabilità di overfitting | Licenza AGPL: solo per confrontare i risultati, il codice non si copia |
| [SakanaAI/AI-Scientist](https://github.com/SakanaAI/AI-Scientist), `perform_review.py` | Recensioni in parallelo, riletture, meta-recensione | Visto per capire il costo delle riletture; non lo seguiamo, perché il verdetto qui è del codice |

## Limiti, detti chiari

- **Lavori letti solo nell'abstract o nella scheda:** White 2000, Hansen 2005, Romano-Wolf 2005, Lo 2002, McLean-Pontiff 2016, Jensen-Kelly-Pedersen 2023, Hou-Xue-Zhang 2020, Politis-Romano 1994, Newey-West 1987, Brown-Warner 1985, MacKinlay 1997, Kolari-Pynnönen 2010 e altri. Per i metodi di questi lavori il riferimento operativo è il codice di `arch` o un testo letto per intero che li riporta. Nessuna frase loro è citata.
- **Le formule estratte dai PDF perdono i simboli matematici.** Per questo le formule usate vengono dal codice pubblicato dagli autori e sono verificate rifacendo i loro esempi numerici.
- **Le probabilità a priori di Harvey 2017 sono una scelta.** Le scriveremo prima e per famiglie di idee, non ritoccate dopo aver visto i risultati.
