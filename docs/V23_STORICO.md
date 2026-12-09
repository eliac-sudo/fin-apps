# v23: le monete appena quotate su Bybit, e quali scendono di più

Eseguito una volta sola il 2026-12-09 con `python -m bzd.v23 storico --confirm`, sulla configurazione `config/setups_v23.json` (SHA-256 `a33f2ed9c3fd7a7fc1e9f98a9a17f68d641d107c7abd96bdb5ad804a0ee52de3`) fissata prima in `docs/PREREGISTRAZIONE_v23.md`. Holm su cinque ipotesi, alpha 0,05.

Regola (la stessa di v19 e v22): due giorni dopo la quotazione short sulla moneta nuova e long su BTC con lo stesso importo, per 30 giorni; funding incassato e pagato, costi 0,2%.

| | Quotazioni | Mesi | Media a operazione | In utile | t | p | Esito |
|---|---:|---:|---:|---:|---:|---:|---|
| H1 Bybit, tutte le quotazioni | 823 | 66 | +12,4% | 71% | +5,92 | 0,000 | supportata |
| H2 Bybit, monete che Binance non ha quotato | 453 | 62 | +13,7% | 73% | +6,01 | 0,000 | supportata |

| | Gruppo A | Gruppo B | Media A | Media B | Differenza | Liquidate A / B | t | p | Esito |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| H3 Bybit, salita dei primi due giorni | 411 salite di più | 412 le altre | +11,5% | +13,4% | −1,9% | 3 / 13 | −0,65 | 0,742 | non supportata |
| H4 Bybit, funding dei primi due giorni | 407 funding più alto | 416 le altre | +12,3% | +12,6% | −0,4% | 7 / 9 | −0,13 | 0,552 | non supportata |
| H5 Binance, monete dei programmi Binance | 110 programmi Binance | 384 le altre | +17,4% | +11,9% | +5,5% | 1 / 9 | +1,25 | 0,106 | non supportata |

Bybit: liquidate 16; senza le 10 migliori +11,4%. Monete quotate anche su Binance entro 30 giorni: 45%. Salita mediana dei primi due giorni −1,4%; funding mediano dei primi due giorni +0,06%.

| Anno (Bybit) | Quotazioni | Media |
|---|---:|---:|
| 2021 | 97 | +0,0% |
| 2022 | 85 | +9,0% |
| 2023 | 118 | +14,3% |
| 2024 | 214 | +13,1% |
| 2025 | 238 | +19,2% |
| 2026 | 71 | +5,8% |

## Come leggerlo
Lo short sulle monete appena quotate regge anche su Bybit: 823 quotazioni, +12,4% a operazione, in utile il 71%. Regge anche sulle 453 monete che Binance non ha quotato (+13,7%), quindi non è un'eco di v22: è la terza conferma indipendente, dopo Hyperliquid e Binance. Come su Binance, il 2026 è più debole (+5,8%) e il 2021 era a zero.

I filtri per scegliere le monete che scendono di più non funzionano. Le monete salite di più nei primi due giorni non scendono di più (−1,9%, al contrario di quanto si pensava), e nemmeno quelle con il funding alto. Le monete dei programmi Binance (Launchpool, Launchpad, HODLer Airdrops, Megadrop) scendono un po' di più (+17,4% contro +11,9%) e sono state liquidate meno (1 su 110 contro 9 su 384), ma la differenza non è abbastanza sicura (p 0,106).

Per la pratica: conviene prendere tutte le monete nuove con posizioni piccole, senza scegliere.
