# Revisione statistica dei test storici

Calcolata il 16/12/2026 da `python -m bzd.revisore` (livello 1, nel codice, gratis). Le regole e le fonti sono in `docs/letteratura/revisore/PROGETTO.md`. Non cambia i verdetti congelati: dà un secondo parere.

## In breve

- Ipotesi registrate: **179** (101 confermative, 78 descrittive). Sono le prove fatte dal programma: ogni prova in più alza la soglia per tutte.
- Confermative con un p-value: 99. Corrette insieme con Holm al 5% e Benjamini-Hochberg-Yekutieli all'1% (Harvey, Liu e Zhu 2016).
- Reggevano nei test: **19**, in 9 famiglie di idee diverse.
- Secondo parere: regge 9, con riserva 2, non più 6, non controllabile 2.
- p-value che non tornano con t e numero di casi: nessuno.

## I risultati che reggevano

| Ipotesi | Famiglia | t (≈ z dal p) | p | Holm programma | BHY programma | P(nessun effetto) 1:1 / 4:1 | Parere | Perché |
|---|---|---|---|---|---|---|---|---|
| v9/results/P1 | copia dei trader Hyperliquid | ≈ 30.3 | 1.8e-201 | sì | sì | 0.0% / 0.0% | **regge** | stessa famiglia di altre 2 conferme (copia dei trader Hyperliquid): contano come una |
| v9/results/P2 | copia dei trader Hyperliquid | ≈ 8.3 | 4.6e-17 | sì | sì | 0.0% / 0.0% | **regge** | stessa famiglia di altre 2 conferme (copia dei trader Hyperliquid): contano come una |
| v9/results/P3 | copia dei trader Hyperliquid | ≈ 3.4 | 3.2e-04 | sì | no | 0.3% / 1.1% | **regge, con note** | non passa BHY all'1% su tutto il programma; stessa famiglia di altre 2 conferme (copia dei trader Hyperliquid): contano come una |
| v4/results/N1 | momentum BYZ/SZT | 3.65 | 1.4e-04 | sì | sì | 0.1% / 0.5% | **con riserva** | netto dei costi negativo (-0.77% medio): regge la statistica, non il guadagno; stessa famiglia di altre 2 conferme (momentum BYZ/SZT): contano come una |
| v4/results/N2 | momentum BYZ/SZT | 3.74 | 1.0e-04 | sì | sì | 0.1% / 0.4% | **con riserva** | netto dei costi negativo (-0.04% medio): regge la statistica, non il guadagno; stessa famiglia di altre 2 conferme (momentum BYZ/SZT): contano come una |
| v4/results/N4 | momentum BYZ/SZT | 2.49 | 0.0066 | no | no | 4.3% / 15.3% | **non più** | non passa Holm al 5% su tutto il programma; non passa BHY all'1% su tutto il programma; t 2.49 sotto la soglia 3; con probabilità a priori 4:1 contro, la probabilità che non ci sia effetto resta 15%; stessa famiglia di altre 2 conferme (momentum BYZ/SZT): contano come una |
| v19/main | short sulle nuove quotazioni | 3.12 | 0.002 | no | no | 0.8% / 3.0% | **non più** | non passa Holm al 5% su tutto il programma; non passa BHY all'1% su tutto il programma; stessa famiglia di altre 5 conferme (short sulle nuove quotazioni): contano come una |
| v22/H1 | short sulle nuove quotazioni | 5.17 | 1.2e-06 | sì | sì | 0.0% / 0.0% | **regge** | stessa famiglia di altre 5 conferme (short sulle nuove quotazioni): contano come una |
| v22/H2 | short sulle nuove quotazioni | 3.76 | 3.3e-04 | sì | no | 0.1% / 0.3% | **regge, con note** | non passa BHY all'1% su tutto il programma; stessa famiglia di altre 5 conferme (short sulle nuove quotazioni): contano come una |
| v23/H1 | short sulle nuove quotazioni | 5.92 | 6.6e-08 | sì | sì | 0.0% / 0.0% | **regge** | stessa famiglia di altre 5 conferme (short sulle nuove quotazioni): contano come una |
| v23/H2 | short sulle nuove quotazioni | 6.01 | 5.7e-08 | sì | sì | 0.0% / 0.0% | **regge** | stessa famiglia di altre 5 conferme (short sulle nuove quotazioni): contano come una |
| v24/binance/H3 | short sulle nuove quotazioni | 2.47 | 0.008 | no | no | 4.5% / 15.9% | **non più** | non passa Holm al 5% su tutto il programma; non passa BHY all'1% su tutto il programma; t 2.47 sotto la soglia 3; con probabilità a priori 4:1 contro, la probabilità che non ci sia effetto resta 16%; stessa famiglia di altre 5 conferme (short sulle nuove quotazioni): contano come una |
| v1/tests/crypto/panic | v1 | 2.17 | 0.016 | no | no | 8.6% / 27.4% | **non più** | non passa Holm al 5% su tutto il programma; non passa BHY all'1% su tutto il programma; t 2.17 sotto la soglia 3; con probabilità a priori 4:1 contro, la probabilità che non ci sia effetto resta 27% |
| v12/results/P | v12 | 2.37 | 0.011 | no | no | 5.7% / 19.5% | **non più** | non passa Holm al 5% su tutto il programma; non passa BHY all'1% su tutto il programma; t 2.37 sotto la soglia 3; con probabilità a priori 4:1 contro, la probabilità che non ci sia effetto resta 19% |
| v14/results/H1 | v14 | 4.28 | 2.5e-05 | sì | sì | 0.0% / 0.0% | **regge** | – |
| v16/H2 | v16 | 4.20 | 1.1e-04 | sì | sì | 0.0% / 0.1% | **regge** | – |
| v25/H1 | v25 | – | – | – | – | – | **non controllabile** | nessun p-value nel file: verdetto da regole (es. utile e capitale), non da un test; stessa famiglia di un'altra conferma (v25): contano come una |
| v25/H2 | v25 | – | – | – | – | – | **non controllabile** | nessun p-value nel file: verdetto da regole (es. utile e capitale), non da un test; stessa famiglia di un'altra conferma (v25): contano come una |
| v3/results/O2 | v3 | 2.89 | 0.0023 | no | no | 1.5% / 5.8% | **non più** | non passa Holm al 5% su tutto il programma; non passa BHY all'1% su tutto il programma; t 2.89 sotto la soglia 3; netto dei costi negativo (-0.95% medio): regge la statistica, non il guadagno; con probabilità a priori 4:1 contro, la probabilità che non ci sia effetto resta 6% |

«P(nessun effetto)» è il p-value «bayesiano» di Harvey (2017): con il fattore di Bayes minimo exp(−Z²/2), la probabilità che l'effetto non ci sia, partendo da pari probabilità (1:1) o da 4 a 1 contro. È un limite favorevole all'idea: il valore vero è più alto. «≈ z» vuol dire che il file non ha un t e lo z viene dal p (v9 usa correlazioni e mediane, non un t-test).

Dove il file del test ha il guadagno netto dei costi, il revisore lo guarda: un risultato che perde dopo i costi non «regge» (v4 e O2 reggono come statistica, non come guadagno). Questo livello non sa se i casi sono davvero indipendenti (v9 conta 4.434 trader su periodi che si sovrappongono).

## Passo due

Sharpe deflazionato, bootstrap a blocchi e Newey-West servono le serie, che i file congelati non tengono: le ricostruisce `bzd/revisione_serie.py` con il codice dei test, senza toccare i verdetti. Risultati in `docs/REVISIONE_SERIE.md`.

## Tutte le ipotesi confermative

| Ipotesi | t | p | n | Esito nel test | Controllo p |
|---|---|---|---|---|---|
| v1/tests/crypto/panic | 2.17 | 0.016 | 131 clusters | supportata | ok |
| v1/tests/crypto/squeeze | -0.03 | 0.51 | 221 clusters | non supportata | ok |
| v1/tests/crypto/overheating | -1.96 | 0.027 | 73 clusters | non supportata | ok |
| v1/tests/equities/panic | 0.03 | 0.49 | 44 clusters | non informativa | ok |
| v1/tests/equities/squeeze | -0.56 | 0.71 | 55 clusters | non supportata | ok |
| v1/tests/equities/overheating | -1.25 | 0.11 | 20 clusters | non informativa | ok |
| v1/tests/bonds/panic | -0.69 | 0.75 | 40 clusters | non informativa | ok |
| v1/tests/bonds/squeeze | 0.35 | 0.36 | 64 clusters | non supportata | ok |
| v1/tests/bonds/overheating | -0.60 | 0.28 | 28 clusters | non informativa | ok |
| v1/tests/commodities/panic | -1.32 | 0.9 | 96 clusters | non supportata | ok |
| v1/tests/commodities/squeeze | 1.49 | 0.069 | 226 clusters | non supportata | ok |
| v1/tests/commodities/overheating | -1.73 | 0.043 | 120 clusters | non supportata | ok |
| v1/tests/fx/panic | 0.10 | 0.46 | 86 clusters | non supportata | ok |
| v1/tests/fx/squeeze | 0.70 | 0.24 | 182 clusters | non supportata | ok |
| v1/tests/fx/overheating | -1.07 | 0.14 | 73 clusters | non supportata | ok |
| v2/primary | 0.26 | 0.4 | 489 clusters | non supportata | ok |
| v2/per_class/fx | 2.12 | 0.018 | 253 clusters | non supportata | ok |
| v2/per_class/commodities | -0.27 | 0.61 | 323 clusters | non supportata | ok |
| v2/per_class/equities | 0.18 | 0.43 | 79 clusters | non supportata | ok |
| v3/results/O1 | -1.08 | 0.86 | 221 clusters | non supportata | ok |
| v3/results/O2 | 2.89 | 0.0023 | 120 clusters | supportata | ok |
| v3/results/Z1 | -3.15 | 1 | 724 clusters | non supportata | ok |
| v3/results/Z2 | -4.31 | 1 | 701 clusters | non supportata | ok |
| v3/results/R1 | 1.05 | 0.15 | 149 clusters | non supportata | ok |
| v3/results/R2 | -0.99 | 0.84 | 164 clusters | non supportata | ok |
| v3/results/T1 | -0.15 | 0.56 | 442 clusters | non supportata | ok |
| v3/results/T2 | -0.32 | 0.63 | 417 clusters | non supportata | ok |
| v3/results/S1 | -0.94 | 0.83 | 472 clusters | non supportata | ok |
| v3/results/S2 | -0.73 | 0.77 | 522 clusters | non supportata | ok |
| v3/results/F1 | -0.25 | 0.6 | 188 clusters | non supportata | ok |
| v3/results/F2 | -0.94 | 0.18 | 232 clusters | non supportata | ok |
| v3/results/M1 | 0.85 | 0.4 | 511 clusters | non supportata | ok |
| v3/results/L1 | -0.95 | 0.83 | 489 clusters | non supportata | ok |
| v3/results/L2 | 2.34 | 0.0098 | 479 clusters | non supportata | ok |
| v4/results/N1 | 3.65 | 1.4e-04 | 646 clusters | supportata | ok |
| v4/results/N2 | 3.74 | 1.0e-04 | 539 clusters | supportata | ok |
| v4/results/N3 | 0.44 | 0.33 | 621 clusters | non supportata | ok |
| v4/results/N4 | 2.49 | 0.0066 | 655 clusters | supportata | ok |
| v4/results/N5 | -2.63 | 1 | 583 clusters | non supportata | ok |
| v4/results/N6 | 1.20 | 0.11 | 616 clusters | non supportata | ok |
| v5/results/E1 | 1.68 | 0.047 | 563 clusters | non supportata | ok |
| v5/results/E2 | 2.12 | 0.017 | 455 clusters | non supportata | ok |
| v5/results/E3 | 0.29 | 0.38 | 133 clusters | non supportata | ok |
| v5/results/E4 | -1.23 | 0.89 | 214 clusters | non supportata | ok |
| v6/results/L1 | 0.86 | 0.2 | 126 clusters | non supportata | ok |
| v6/results/L2 | 1.96 | 0.03 | 29 clusters | non informativa | ok |
| v6/results/L3 | 2.19 | 0.015 | 118 clusters | non supportata | ok |
| v6/results/L4 | 2.28 | 0.012 | 502 clusters | non supportata | ok |
| v6/results/F1 | 0.82 | 0.22 | 12 clusters | non informativa | ok |
| v7/results/C1 | 1.99 | 0.025 | 124 clusters | non supportata | ok |
| v7/results/C2 | 0.56 | 0.29 | 152 clusters | non supportata | ok |
| v7/results/C3 | 2.10 | 0.019 | 134 clusters | non supportata | ok |
| v7/results/C4 | 1.12 | 0.13 | 142 clusters | non supportata | ok |
| v8/results/G1 | -2.23 | 0.99 | 67 clusters | non supportata | ok |
| v8/results/G2 | -0.46 | 0.67 | 21 clusters | non informativa | ok |
| v9/results/P1 | – | 1.8e-201 | 4434 n | supportata | – |
| v9/results/P2 | – | 4.6e-17 | 50 n | supportata | – |
| v9/results/P3 | – | 3.2e-04 | 150 n | supportata | – |
| v10/results/S1 | – | 1 | 70 months | non supportata | – |
| v10/results/S2 | – | 1 | 70 months | non supportata | – |
| v10/results/S3 | – | 0.018 | 48 months | non supportata | – |
| v10/results/S4 | – | 1 | 70 months | non supportata | – |
| v10/results/S5 | – | 1 | 70 months | non supportata | – |
| v10/results/S6 | – | 1 | 70 months | non supportata | – |
| v10/results/S7 | – | 1 | 70 months | non supportata | – |
| v11/results/H1 | – | 0.99 | 150 months | non supportata | – |
| v11/results/H2 | – | 0.83 | 136 months | non supportata | – |
| v11/results/H3 | – | 0.31 | 38 months | non supportata | – |
| v12/results/P | 2.37 | 0.011 | 41 n | supportata | – |
| v13/results/P | 0.49 | 0.31 | – | nessuna differenza: il bot resta com'è | – |
| v14/results/H1 | 4.28 | 2.5e-05 | 84 events | supportata | ok |
| v14/results/H2 | -0.20 | 0.58 | 359 events | non supportata | ok |
| v15/H1 | -1.36 | 0.91 | 84 months | non supportata | ok |
| v16/H1 | -3.49 | 1 | 29 weeks | non supportata | ok |
| v16/H2 | 4.20 | 1.1e-04 | 30 weeks | supportata | ok |
| v17/H1 | 0.70 | 0.24 | 203 months | non supportata | ok |
| v17/H2 | -0.34 | 0.63 | 203 months | non supportata | ok |
| v17/H3 | 1.61 | 0.059 | – | non supportata | – |
| v18/H1 | 1.56 | 0.061 | 203 months | non supportata | ok |
| v18/H2 | 0.32 | 0.38 | – | non supportata | – |
| v19/main | 3.12 | 0.002 | 30 months | supportata | ok |
| v20/main | -5.30 | 1 | 35 months | non supportata | ok |
| v21/main | -0.32 | 0.75 | 766 events | non supportata | ok |
| v22/H1 | 5.17 | 1.2e-06 | 67 months | supportata | ok |
| v22/H2 | 3.76 | 3.3e-04 | 34 months | supportata | ok |
| v23/H1 | 5.92 | 6.6e-08 | 66 months | supportata | ok |
| v23/H2 | 6.01 | 5.7e-08 | 62 months | supportata | ok |
| v23/H3 | -0.65 | 0.74 | – | non supportata | – |
| v23/H4 | -0.13 | 0.55 | – | non supportata | – |
| v23/H5 | 1.25 | 0.11 | – | non supportata | – |
| v24/bybit/H1 | 1.63 | 0.054 | 66 months | non supportata | ok |
| v24/bybit/H2 | 0.37 | 0.36 | 66 months | non supportata | ok |
| v24/bybit/H3 | 2.08 | 0.021 | 66 months | non supportata | ok |
| v24/bybit/H4 | -0.23 | 0.59 | 66 months | non supportata | ok |
| v24/binance/H1 | 0.32 | 0.37 | 67 months | non supportata | ok |
| v24/binance/H2 | 1.13 | 0.13 | 67 months | non supportata | ok |
| v24/binance/H3 | 2.47 | 0.008 | 67 months | supportata | ok |
| v24/binance/H4 | 0.29 | 0.39 | 67 months | non supportata | ok |
| v25/H1 | – | – | – | supportata | – |
| v25/H2 | – | – | – | supportata | – |
| v26/main | 2.18 | 0.019 | 31 n | non supportata | ok |
