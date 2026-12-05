# v10: le strategie dei video YouTube più visti, sulla storia

Eseguito una volta sola il 05/12/2026 con `python -m bzd.v10 storico --confirm`, sulla configurazione `config/setups_v10.json` (SHA-256 `fd559785f4d3699b29a2c90918fc581805daa1687c9ad354efc1c837fcf94058`) fissata prima in `docs/PREREGISTRAZIONE_v10.md`.

Ogni operazione è misurata in R (1 R = la distanza tra entrata e stop), al netto dei costi. «Supportata» vuol dire: guadagno medio al mese sopra zero, con la correzione di Holm sulle 7 strategie.

| | Strategia | Operazioni | Vincenti | Media lorda | Media netta | Totale netto | Esito |
|---|---|---:|---:|---:|---:|---:|---|
| S1 | MACD sotto/sopra lo zero con EMA 200 (TradingLab) | 1786 | 38% | −0,04 R | −0,14 R | −255,16 R | non supportata |
| S2 | Falsa rottura della prima candela a 4 ore (Data Trader) | 4804 | 32% | −0,10 R | −0,27 R | −1310,28 R | non supportata |
| S3 | RSI 10 sotto 30 con S&P 500 sopra la media a 200 giorni (Rayner Teo) | 52 | 75% | +0,88% a operazione | +0,72% oltre il tenere SPY | – | non supportata |
| S4 | Engulfing con EMA 200 e RSI sopra/sotto 50 (Data Trader) | 30576 | 31% | −0,09 R | −0,32 R | −9660,00 R | non supportata |
| S5 | Scalping EMA 9 e 15 con candela forte (The Trade Room) | 66475 | 30% | −0,10 R | −0,35 R | −23544,26 R | non supportata |
| S6 | Rifiuto del massimo/minimo di ieri sull'1 minuto (Stock Learners) | 3791 | 35% | +0,01 R | −0,23 R | −878,49 R | non supportata |
| S7 | Rottura di struttura, retest ed engulfing sull'oro (Brad Goh) | 8976 | 31% | −0,07 R | −0,36 R | −3211,37 R | non supportata |

## Per mercato

| | Mercato | Operazioni | Vincenti | Media netta |
|---|---|---:|---:|---:|
| S1 | BTC | 356 | 40% | −0,11 R |
| S1 | ETH | 359 | 41% | −0,08 R |
| S1 | Oro (PAXG) | 523 | 36% | −0,21 R |
| S1 | EUR/USD (EURUSDT) | 548 | 38% | −0,14 R |
| S2 | BTC | 1445 | 36% | −0,19 R |
| S2 | Oro (PAXG) | 1729 | 29% | −0,37 R |
| S2 | EUR/USD (EURUSDT) | 1630 | 32% | −0,25 R |
| S4 | BTC | 7513 | 35% | −0,25 R |
| S4 | ETH | 8613 | 37% | −0,17 R |
| S4 | Oro (PAXG) | 7825 | 24% | −0,52 R |
| S4 | EUR/USD (EURUSDT) | 6625 | 28% | −0,35 R |
| S5 | BTC | 14265 | 34% | −0,29 R |
| S5 | ETH | 17582 | 35% | −0,23 R |
| S5 | Oro (PAXG) | 15128 | 23% | −0,57 R |
| S5 | EUR/USD (EURUSDT) | 19500 | 30% | −0,34 R |
| S6 | Oro (PAXG) | 1302 | 32% | −0,30 R |
| S6 | BTC | 1120 | 35% | −0,23 R |
| S6 | ETH | 1369 | 37% | −0,17 R |
| S7 | Oro (PAXG) | 1911 | 23% | −0,58 R |
| S7 | BTC | 2381 | 33% | −0,34 R |
| S7 | ETH | 3286 | 35% | −0,25 R |
| S7 | EUR/USD (EURUSDT) | 1398 | 30% | −0,34 R |

## Rayner Teo, il suo periodo e dopo

Fino al 2019 (il periodo del suo test, 1996–2019): 39 operazioni, 79% vincenti (lui dichiara 36 e 88,89%). Dal 2020 il guadagno medio oltre il tenere SPY è −0,30% a operazione.

## Cosa non è stato testato

- `2h5ryPi6ZYo`: double top at a higher-timeframe level: zones drawn by judgement
- `ZX-Tp4zgJYc`: an overview of 22 concepts, not a strategy
- `e-QmGJU1XYc`: supply/demand zones drawn by judgement
- `8F3mdBtygzQ`: reading the tape on US stocks
- `AY7fWmE1CBk`: zones by judgement, moving averages not named
- `h-Z7CEqBO3s`: zones and trendlines by judgement
- `5X_ZcifasBg`: needs a scanner of US small caps at the open (no free data)
- `fEQadvrrXl4`: rules not found
