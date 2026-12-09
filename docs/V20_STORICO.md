# v20: la differenza di funding tra Hyperliquid e Binance

Eseguito una volta sola il 2026-12-09 con `python -m bzd.v20 storico --confirm`, sulla configurazione `config/setups_v20.json` (SHA-256 `02362baf3ee2d9d9c138eb052c980857322af1d926797a364dacc983cdd57f0e`) fissata prima in `docs/PREREGISTRAZIONE_v20.md`.

Regola: ogni giorno, per ogni moneta, se negli ultimi 7 giorni il funding di Hyperliquid ha pagato più di quello di Binance di oltre il 10% l'anno, short su Hyperliquid e long su Binance (al contrario se è più basso); altrimenti fermi. Capitale metà dell'importo, costi 0,1% per gamba a ogni apertura o chiusura.

**98 monete, 35 mesi: −9,08% l'anno sul capitale contro +4,27% dei T-bill, −13,35% sopra; t -5.30, p 1.000: non supportata.**

Mese peggiore sopra i T-bill −2,66%; mesi sopra i T-bill 9%; giorni con una posizione aperta 25%.

| Anno | Rendimento sul capitale |
|---|---:|
| 2024 | +4,36% |
| 2025 | −17,09% |
| 2026 | −13,75% |

| Moneta | All'anno (sul capitale di quella moneta) | Giorni aperti |
|---|---:|---:|
| UMA | +60,70% | 31% |
| DASH | +19,10% | 46% |
| ZEC | +16,78% | 49% |
| XMR | +16,12% | 61% |
| DOGE | +10,83% | 27% |
| LDO | +8,19% | 29% |
| ACE | +7,21% | 29% |
| RUNE | +6,49% | 27% |
| FXS | +6,36% | 19% |
| AAVE | +6,18% | 32% |
| NEAR | +6,06% | 32% |
| PENDLE | +5,86% | 32% |
| AR | +5,27% | 25% |
| IOTA | +5,23% | 39% |
| MINA | +4,30% | 35% |
| ORDI | +4,02% | 14% |
| MKR | +3,76% | 22% |
| STX | +3,74% | 28% |
| TIA | +3,43% | 37% |
| LINK | +3,29% | 20% |
| SNX | +3,28% | 23% |
| FTT | +3,03% | 40% |
| CFX | +3,00% | 23% |
| ENS | +2,71% | 33% |
| ETC | +2,65% | 19% |
| APE | +2,64% | 19% |
| DYDX | +2,56% | 15% |
| UNI | +2,39% | 22% |
| FET | +1,81% | 39% |
| RSR | +1,63% | 21% |
| FIL | +1,57% | 17% |
| SUSHI | +1,32% | 21% |
| BTC | +1,06% | 21% |
| SUI | +1,02% | 22% |
| LTC | +0,97% | 15% |
| SEI | +0,79% | 35% |
| CELO | +0,77% | 38% |
| ETH | +0,56% | 17% |
| XLM | +0,49% | 28% |
| SOL | +0,29% | 25% |
| INJ | +0,20% | 27% |
| AXS | +0,05% | 48% |
| TRB | −0,08% | 10% |
| CRV | −0,20% | 25% |
| SAND | −0,38% | 33% |
| PEOPLE | −0,41% | 7% |
| AVAX | −0,58% | 29% |
| OP | −0,70% | 24% |
| APT | −0,72% | 26% |
| GMT | −0,80% | 29% |
| HBAR | −0,82% | 28% |
| BNB | −0,91% | 22% |
| ADA | −1,23% | 20% |
| GALA | −1,49% | 17% |
| MEME | −1,57% | 27% |
| ICP | −1,62% | 27% |
| KAS | −1,65% | 34% |
| XRP | −1,65% | 19% |
| ZEN | −2,23% | 9% |
| ALGO | −2,43% | 31% |
| IMX | −2,55% | 31% |
| WLD | −2,69% | 34% |
| GMX | −2,81% | 25% |
| YGG | −2,84% | 19% |
| JTO | −2,93% | 33% |
| PYTH | −3,23% | 17% |
| SUPER | −3,48% | 35% |
| NEO | −3,99% | 18% |
| BSV | −4,13% | 42% |
| BCH | −4,27% | 22% |
| BLUR | −4,40% | 33% |
| COMP | −4,88% | 25% |
| ARB | −5,06% | 22% |
| TRX | −5,30% | 24% |
| GAS | −5,32% | 31% |
| POLYX | −5,47% | 33% |
| BIGTIME | −5,81% | 30% |
| ATOM | −5,84% | 29% |
| DOT | −6,11% | 15% |
| CAKE | −6,65% | 29% |
| RNDR | −6,71% | 11% |
| ORBS | −13,54% | 19% |
| BADGER | −13,98% | 17% |
| MAV | −14,53% | 19% |
| ARK | −22,99% | 31% |
| FTM | −25,64% | 20% |
| USTC | −32,38% | 16% |
| BNT | −46,44% | 8% |
| RDNT | −46,53% | 20% |
| BLZ | −49,41% | 8% |
| NTRN | −49,64% | 13% |
| STG | −59,69% | 14% |
| ILV | −64,78% | 12% |
| LOOM | −70,59% | 16% |
| OGN | −71,14% | 12% |
| CYBER | −87,50% | 13% |
| STRAX | −127,92% | 4% |
| MATIC | −222,26% | 7% |

## Come leggerlo
Non regge, e non per poco: sopra i T-bill solo 3 mesi su 35. Calcolo fatto dopo, solo descrittivo: prima dei costi la regola rende circa zero (−0,6% l'anno sul capitale), i costi di apertura e chiusura delle due gambe valgono 8,5% l'anno. Quando il funding di Hyperliquid si stacca da quello di Binance per una settimana, la settimana dopo la differenza non continua abbastanza da pagare il cambio di posizione. Il 2024 era positivo (+4,4%), poi la differenza si è chiusa: altri hanno cominciato a prenderla.
