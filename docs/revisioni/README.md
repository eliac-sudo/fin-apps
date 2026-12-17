# Revisioni dell'agente (livello 2)

Haiku 5.5 ha riletto 26 test il 16 e 17 dicembre 2026 (`python -m bzd.revisore_agente tutti`), costo 0.44 $. Ogni problema qui sotto è stato confermato da una seconda domanda separata; 33 problemi non confermati sono stati scartati dal codice. Sono obiezioni da leggere, non verdetti: il modello è piccolo e a volte legge male (per esempio su v23 D5 scrive che il rapporto non dice che il risultato regge, mentre lo dice). Le risposte cambiano un po' da un giro all'altro: v19 al primo giro aveva 4 problemi, a questo 2.

## Problemi confermati, per domanda

| Domanda | Test con il problema |
|---|---|
| D5. La correzione per test multipli dentro il test è dichiarata prima, e il rapporto del revisore dice che il risultato regge su tutto il programma? | 19: v1, v2, v4, v6, v7, v8, v10, v11, v12, v13, v14, v15, v18, v19, v21, v23, v24, v25, v26 |
| D1. L'ipotesi ha una ragione economica scritta prima di guardare i risultati? | 16: v1, v4, v5, v7, v8, v10, v12, v15, v17, v18, v20, v21, v22, v23, v24, v26 |
| D8. I costi (commissioni, slippage, funding) sono inclusi e dichiarati prima? | 15: v3, v4, v5, v6, v8, v10, v11, v12, v15, v17, v18, v20, v21, v22, v26 |
| D6. Il t del risultato principale supera 3? | 14: v1, v2, v3, v5, v6, v12, v13, v15, v17, v18, v20, v21, v24, v26 |
| D7. I casi si sovrappongono nel tempo (posizioni aperte insieme, stesse date), e il test o il revisore ne tengono conto? | 10: v2, v3, v7, v9, v10, v12, v16, v18, v20, v26 |
| D11. Il risultato è stabile nel tempo (anni, prima e seconda metà)? | 10: v7, v9, v14, v15, v18, v20, v21, v22, v23, v24 |
| D4. Tutte le varianti provate (soglie, orizzonti, filtri, mercati) sono contate fra le ipotesi? | 9: v2, v3, v5, v16, v17, v18, v21, v24, v25 |
| D12. È prevista una prova sui dati futuri con regole congelate prima di guardarli? | 5: v2, v12, v14, v17, v18 |
| D3. Periodo, mercati e campione sono fissati prima e restano quelli nei risultati? | 5: v8, v12, v16, v18, v25 |
| D13. Le frasi del rapporto storico sono coerenti con i numeri del file dei risultati? | 5: v10, v16, v17, v19, v21 |
| D9. Esclusioni di casi, mercati o valori estremi sono decise prima e scritte? | 4: v1, v4, v11, v16 |
| D10. Il risultato dipende da pochi casi (per esempio senza i 10 migliori)? | 4: v11, v12, v13, v25 |

## Per test

| Test | ok | problema | non verificabile | Revisione |
|---|---|---|---|---|
| v1 | 5 | 4 | 4 | [v1.md](v1.md) |
| v2 | 5 | 5 | 3 | [v2.md](v2.md) |
| v3 | 6 | 4 | 3 | [v3.md](v3.md) |
| v4 | 8 | 4 | 1 | [v4.md](v4.md) |
| v5 | 6 | 4 | 3 | [v5.md](v5.md) |
| v6 | 5 | 3 | 5 | [v6.md](v6.md) |
| v7 | 5 | 4 | 4 | [v7.md](v7.md) |
| v8 | 4 | 4 | 5 | [v8.md](v8.md) |
| v9 | 7 | 2 | 4 | [v9.md](v9.md) |
| v10 | 3 | 5 | 5 | [v10.md](v10.md) |
| v11 | 4 | 4 | 5 | [v11.md](v11.md) |
| v12 | 2 | 8 | 3 | [v12.md](v12.md) |
| v13 | 5 | 3 | 5 | [v13.md](v13.md) |
| v14 | 6 | 3 | 4 | [v14.md](v14.md) |
| v15 | 4 | 5 | 4 | [v15.md](v15.md) |
| v16 | 6 | 5 | 2 | [v16.md](v16.md) |
| v17 | 5 | 6 | 2 | [v17.md](v17.md) |
| v18 | 3 | 9 | 1 | [v18.md](v18.md) |
| v19 | 8 | 2 | 3 | [v19.md](v19.md) |
| v20 | 3 | 5 | 5 | [v20.md](v20.md) |
| v21 | 4 | 7 | 2 | [v21.md](v21.md) |
| v22 | 8 | 3 | 2 | [v22.md](v22.md) |
| v23 | 7 | 3 | 3 | [v23.md](v23.md) |
| v24 | 5 | 5 | 3 | [v24.md](v24.md) |
| v25 | 7 | 4 | 2 | [v25.md](v25.md) |
| v26 | 4 | 5 | 4 | [v26.md](v26.md) |
