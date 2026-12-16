# Revisione statistica, passo due: le serie dei test che reggono

Calcolata il 2026-12-16 da `python -m bzd.revisione_serie`. Ogni serie è ricostruita con il codice del test e i dati già sul server; prima si controlla che il t ricostruito sia quello congelato. Fonti dei controlli in `docs/letteratura/revisore/PROGETTO.md`. Prove contate nel programma: 101 ipotesi confermative, 179 in tutto.

| Test | Unità | t (congelato) | t Newey-West | p bootstrap a blocchi | Sharpe deflazionato (101 / tutte) | Prima metà → seconda | Senza i 10 migliori | Parere | Note |
|---|---|---|---|---|---|---|---|---|---|
| v14/results/H1 | 84 mesi | 4.28 (4.28) | 2.59 | 0.0355 (blocco 11.4) | 0.999 / 0.998 | +1.07% → +0.09% | – | **regge** | seconda metà +0.1% contro +1.1% della prima: in calo |
| v16/H2 | 30 settimane | 4.20 (4.20) | 4.40 | 0.0006 (blocco 1.0) | 0.983 / 0.969 | +0.13% → +0.11% | – | **regge** | – |
| v22/H1 | 67 mesi | 5.17 (5.17) | 5.26 | 0.0001 (blocco 1.0) | 0.986 / 0.979 | +11.76% → +11.96% | +11.3% | **regge** | – |
| v22/H2 | 34 mesi | 3.76 (3.76) | 3.45 | 0.0002 (blocco 1.0) | 0.882 / 0.838 | +14.31% → +9.61% | +11.8% | **con riserva** | Sharpe deflazionato 0.84 sotto 0,95 con tutte le prove del programma |
| v23/H1 | 66 mesi | 5.92 (5.92) | 5.27 | 0.0001 (blocco 1.0) | 0.999 / 0.999 | +12.53% → +13.33% | +11.4% | **regge** | – |
| v23/H2 | 62 mesi | 6.01 (6.01) | 6.40 | 0.0001 (blocco 2.1) | 0.998 / 0.997 | +13.90% → +19.35% | +11.9% | **regge** | – |
| v4/results/N1 | 646 gruppi di eventi | 3.65 (3.65) | 3.41 | 0.0005 (blocco 2.4) | 0.865 / 0.818 | +0.61% → +0.75% | +1.5% | **con riserva** | Sharpe deflazionato 0.82 sotto 0,95 con tutte le prove del programma |
| v4/results/N2 | 539 gruppi di eventi | 3.74 (3.74) | 3.58 | 0.0003 (blocco 2.4) | 0.906 / 0.866 | +0.49% → +0.77% | +1.3% | **con riserva** | Sharpe deflazionato 0.87 sotto 0,95 con tutte le prove del programma |

Medie per unità (mese o settimana). Lo Sharpe deflazionato usa come varianza degli Sharpe delle prove il valore sotto l'ipotesi nulla, 1/(T−1): non abbiamo gli Sharpe di tutte le prove. Sopra 0,95 vuol dire che il risultato regge anche contando quante idee abbiamo provato.

## Non ricostruiti

- **v9**: correlazioni e mediane fra trader in una sola finestra: non è una serie di rendimenti nel tempo, Sharpe e bootstrap a blocchi non si applicano.
