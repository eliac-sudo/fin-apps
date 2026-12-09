# v13: lo strangle del bot dopo un crollo di BTC, sulla storia

Eseguito una volta sola il 2026-12-09 con `scripts/research/vol_backtest5.py --confirm`, sulla configurazione `config/setups_v13.json` (SHA-256 `60ff8cc63760b3a3e688cdb2edff4d48fc5a162c0515d13d0c67f353818681cd`) fissata prima in `docs/PREREGISTRAZIONE_v13.md`.

Operazioni: 280 entrate DH2m su BTC (strangle 25Δ venduto da maker ogni lunedì e coperto ogni giorno), in % del nozionale, con costi e funding.

| | Entrate | Medio | Vinte | Peggiore | 5% peggiori |
|---|---:|---:|---:|---:|---:|
| A: crollo oltre 3σ nei 7 giorni prima | 18 | +2,22% | 67% | −3,7% | −3,7% |
| B: le altre | 262 | +0,71% | 64% | −11,1% | −7,9% |

**Differenza A − B: +1,50%, t +0,49.** Esito: nessuna differenza: il bot resta com'è.

Entrate di A per anno: 2020: 1, 2021: 4, 2022: 5, 2023: 1, 2024: 2, 2025: 3, 2026: 2.

## Descrittivo: con −2σ

A 50 entrate, +1,46%; B 230, +0,67%; differenza +0,79%, t +0,56.

## Come leggerlo

Le entrate dopo un crollo sono troppo poche per dire che rendono di più o di meno. Se una direzione c'è, è quella del filtro F3 del 24 novembre: chi vende volatilità è pagato di più proprio quando c'è paura. Il filtro «dopo un crollo non vendere», suggerito da v12, non ha appoggio: il bot continua a vendere ogni settimana.
