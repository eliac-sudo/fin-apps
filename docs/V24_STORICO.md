# v24: le code dello short sulle monete nuove

Eseguito una volta sola il 2026-12-09 con `python -m bzd.v24 storico --confirm`, sulla configurazione `config/setups_v24.json` (SHA-256 `dce0600b56a682c9af3e31927972dc1ef077ff16a471d5c9a96b7055a4573da0`) fissata prima in `docs/PREREGISTRAZIONE_v24.md`.

Gli eventi di v22 (Binance) e v23 (Bybit), 2021–2026, seguiti giorno per giorno con il massimo di ogni candela: short a leva 1 liquidato se la moneta arriva a +90% dall'ingresso. Holm su quattro ipotesi dentro ogni exchange; un'ipotesi regge solo se regge su tutti e due.

## Come leggerlo
- **Media a operazione:** guadagno medio di uno short con lo stesso importo di capitale, coperto con BTC, al netto di funding e costi.
- **Peggiori 5%:** la media del 5% di operazioni andate peggio: misura quanto fanno male le code.
- **Solo ingresso e uscita:** il conto di v22 e v23, che ignorava cosa succedeva in mezzo.

| Ipotesi | Bybit: differenza | p | Binance: differenza | p | Esito |
|---|---:|---:|---:|---:|---|
| H1 Con le liquidazioni vere | +4,3% | 0,054 | +1,2% | 0,374 | non supportata |
| H2 Stop a +25% | +0,7% | 0,358 | +2,9% | 0,131 | non supportata |
| H3 Stop a +50% | +2,6% | 0,021 | +4,7% | 0,008 | non supportata |
| H4 Ingresso al quinto giorno | −0,3% | 0,592 | +0,5% | 0,386 | non supportata |

H1 è la media per mese con le liquidazioni vere; H2–H4 la differenza media per mese rispetto a nessuno stop, sugli stessi eventi.

## Bybit: 823 quotazioni

| | Media a operazione | In utile | Liquidate | Stop scattati | Peggiori 5% |
|---|---:|---:|---:|---:|---:|
| Solo ingresso e uscita (v22/v23) | +12,4% | | 16 a −100% | | −93,8% |
| Nessuno stop | +2,6% | 68% | 141 | 0 | −100,0% |
| Stop a +25% | +4,1% | 48% | 0 | 398 | −38,5% |
| Stop a +50% | +5,5% | 62% | 0 | 234 | −64,8% |
| Ingresso al 5° giorno | +2,5% | 69% | 131 | 0 | −100,0% |
| Nessuno stop, leva 0,5 | +1,1% | | 62 | | −100,0% |

| Anno | Quotazioni | Solo ingresso e uscita | Nessuno stop | Stop a +50% |
|---|---:|---:|---:|---:|
| 2021 | 97 | +0,0% | −3,3% | −0,3% |
| 2022 | 85 | +9,0% | +3,9% | +2,1% |
| 2023 | 118 | +14,3% | +4,4% | +8,4% |
| 2024 | 214 | +13,1% | +2,4% | +8,3% |
| 2025 | 238 | +19,2% | +5,9% | +7,1% |
| 2026 | 71 | +5,8% | −4,5% | −0,9% |

## Binance: 600 quotazioni

| | Media a operazione | In utile | Liquidate | Stop scattati | Peggiori 5% |
|---|---:|---:|---:|---:|---:|
| Solo ingresso e uscita (v22/v23) | +12,5% | | 11 a −100% | | −92,9% |
| Nessuno stop | +0,6% | 70% | 121 | 0 | −100,0% |
| Stop a +25% | +3,5% | 47% | 0 | 320 | −39,5% |
| Stop a +50% | +5,0% | 63% | 0 | 194 | −64,7% |
| Ingresso al 5° giorno | +1,0% | 70% | 112 | 0 | −100,0% |
| Nessuno stop, leva 0,5 | +1,7% | | 42 | | −100,0% |

| Anno | Quotazioni | Solo ingresso e uscita | Nessuno stop | Stop a +50% |
|---|---:|---:|---:|---:|
| 2021 | 56 | +7,6% | −18,2% | −2,0% |
| 2022 | 24 | +11,0% | +11,0% | +10,8% |
| 2023 | 97 | +11,4% | +7,8% | +5,8% |
| 2024 | 131 | +14,1% | +3,0% | +10,1% |
| 2025 | 240 | +15,0% | +1,3% | +4,2% |
| 2026 | 52 | +5,2% | −6,6% | −1,4% |
