# v15: il carry sul funding aperto solo quando paga, sulla storia

H1 eseguito una volta sola il 2026-12-09 con `python -m bzd.v15 storico --confirm`, sulla configurazione `config/setups_v15.json` (SHA-256 `290803f2b06f9c10fd550d0c7fe22afed27d03196754f92685e0753338eac492`) fissata prima in `docs/PREREGISTRAZIONE_v15.md`.

Regola: ogni giorno, per BTC ed ETH, carry aperto se il funding degli ultimi 7 giorni (all'anno, sul capitale) supera il T-bill; altrimenti fermi al tasso del T-bill. Ogni cambio costa lo 0,1% del nozionale. Funding di Binance.

**Filtrato meno sempre aperto: −0,025% al mese su 84 mesi, t −1,36, p 0,911.** Esito: non supportata.

| | All'anno | Mese peggiore |
|---|---:|---:|
| Carry filtrato | +9,53% | −0,28% |
| Carry sempre aperto (v14) | +9,84% | −0,49% |
| T-bill | +2,87% | |

Aperto il 67% dei giorni; cambi: BTC 105, ETH 114.

| Anno | Filtrato | Sempre aperto | T-bill | Giorni aperti |
|---|---:|---:|---:|---:|
| 2019 | +0,19% | +0,40% | +0,13% | 77% |
| 2020 | +17,54% | +17,76% | +0,37% | 92% |
| 2021 | +26,52% | +27,08% | +0,05% | 95% |
| 2022 | +1,79% | +1,82% | +2,00% | 58% |
| 2023 | +5,67% | +6,31% | +5,06% | 55% |
| 2024 | +9,69% | +9,80% | +4,98% | 77% |
| 2025 | +2,91% | +3,86% | +4,07% | 49% |
| 2026 | +2,39% | +1,82% | +3,42% | 37% |

## H2, sui dati futuri di Hyperliquid

Dal 10 dicembre 2026, un solo sguardo il 10 giugno 2027 (`python -m bzd.v15 giudizio --confirm`). Fino ad allora `python -m bzd.v15 stato` mostra solo i giorni contati e la quota di giorni aperti.
