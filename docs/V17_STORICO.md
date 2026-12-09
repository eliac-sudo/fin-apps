# v17: tre premi al rischio conosciuti

Eseguito una volta sola il 2026-12-09 con `python -m bzd.v17 storico --confirm`, sulla configurazione `config/setups_v17.json` (SHA-256 `0f2f902a84fca2512fbb4e159de024ea5a5fb9c46a75772e5293dfce591959df`) fissata prima in `docs/PREREGISTRAZIONE_v17.md`. Holm su tre ipotesi, alpha 0,05.

| | Periodo | Misura | All'anno | t | p | Esito |
|---|---|---|---:|---:|---:|---|
| H1 Carry delle valute G10 | 203 mesi dal 2010 | rendimento long-short | +1,11% | +0,70 | 0,243 | non supportata |
| H2 Vendere put sull'S&P 500 (indice Cboe PUT) | 203 mesi dal 2010 | alpha contro SPY (beta 0,58) | −0,50% | −0,34 | 0,633 | non supportata |
| H3 Base dei future trimestrali cripto (Deribit) | 30 trimestri dal 2019 | sopra i T-bill | +1,55% | +1,61 | 0,059 | non supportata |

## H1, carry delle valute

Long sulle 3 valute G10 con il tasso più alto, short sulle 3 con il più basso, ogni mese. Dal 2010: +1,11% l'anno, volatilità +6,5%, mese peggiore −5,36%, mesi positivi 55%. Prima, 1999–2009 (solo descrittivo): +6,60% l'anno su 132 mesi.

| Anno | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Rendimento | +1,7% | +2,2% | +8,9% | −7,9% | −2,7% | −6,6% | +7,4% | −3,2% | +1,5% | +2,7% | −1,7% | +3,7% | −2,7% | +0,8% | +6,8% | −0,3% | +8,2% |

## H2, vendere put sull'S&P 500

Indice Cboe PUT contro SPY: PUT +8,00% l'anno con volatilità +9,6% (mese peggiore −13,42%); SPY +13,74% con +14,3% (mese peggiore −12,49%). L'alpha è quanto PUT rende in più di quello che spiegherebbe la sua esposizione al mercato (beta 0,58).

## H3, base dei future trimestrali cripto

Comprare BTC o ETH e vendere il future trimestrale di Deribit, fino alla scadenza: +4,20% l'anno sul capitale contro +2,65% dei T-bill; trimestre peggiore sopra i T-bill −1,68%, trimestri sopra i T-bill 53%.

| Scadenza | Moneta | Base all'anno | Sopra i T-bill nel trimestre |
|---|---|---:|---:|
| 2019-06-28 | BTC | −1,8% | −1,06% |
| 2019-06-28 | ETH | +4,4% | +0,17% |
| 2019-09-27 | BTC | +9,4% | +1,23% |
| 2019-09-27 | ETH | +11,0% | +1,54% |
| 2019-12-27 | BTC | +1,5% | −0,26% |
| 2019-12-27 | ETH | +1,3% | −0,31% |
| 2020-03-27 | BTC | +4,4% | +0,38% |
| 2020-03-27 | ETH | +3,0% | +0,09% |
| 2020-06-26 | BTC | −3,9% | −0,89% |
| 2020-06-26 | ETH | −11,8% | −2,46% |
| 2020-09-25 | BTC | +2,2% | +0,28% |
| 2020-09-25 | ETH | +3,5% | +0,53% |
| 2020-12-25 | BTC | +6,8% | +1,21% |
| 2020-12-25 | ETH | +3,8% | +0,60% |
| 2021-03-26 | BTC | +20,2% | +3,84% |
| 2021-03-26 | ETH | +16,8% | +3,18% |
| 2021-06-25 | BTC | +19,3% | +3,68% |
| 2021-06-25 | ETH | +19,9% | +3,79% |
| 2021-09-24 | BTC | +3,5% | +0,55% |
| 2021-09-24 | ETH | +2,0% | +0,26% |
| 2021-12-31 | BTC | +6,4% | +1,22% |
| 2021-12-31 | ETH | +5,3% | +1,01% |
| 2022-03-25 | BTC | +7,8% | +1,28% |
| 2022-03-25 | ETH | +8,0% | +1,33% |
| 2022-06-24 | BTC | +5,3% | +0,79% |
| 2022-06-24 | ETH | +5,8% | +0,89% |
| 2022-09-30 | BTC | +0,6% | −0,44% |
| 2022-09-30 | ETH | −0,2% | −0,59% |
| 2022-12-30 | BTC | +0,6% | −0,79% |
| 2022-12-30 | ETH | −1,3% | −1,17% |
| 2023-03-31 | BTC | −1,9% | −1,56% |
| 2023-03-31 | ETH | −1,4% | −1,45% |
| 2023-06-30 | BTC | +4,5% | −0,38% |
| 2023-06-30 | ETH | +4,6% | −0,36% |
| 2023-09-29 | BTC | +5,0% | −0,41% |
| 2023-09-29 | ETH | +4,2% | −0,56% |
| 2023-12-29 | BTC | +4,3% | −0,58% |
| 2023-12-29 | ETH | +3,8% | −0,68% |
| 2024-03-29 | BTC | +16,0% | +1,76% |
| 2024-03-29 | ETH | +17,4% | +2,02% |
| 2024-06-28 | BTC | +22,4% | +3,01% |
| 2024-06-28 | ETH | +21,3% | +2,79% |
| 2024-09-27 | BTC | +9,7% | +0,51% |
| 2024-09-27 | ETH | +9,8% | +0,53% |
| 2024-12-27 | BTC | +7,6% | +0,27% |
| 2024-12-27 | ETH | +6,7% | +0,09% |
| 2025-03-28 | BTC | +10,9% | +0,99% |
| 2025-03-28 | ETH | +10,6% | +0,94% |
| 2025-06-27 | BTC | +4,7% | −0,22% |
| 2025-06-27 | ETH | +4,1% | −0,34% |
| 2025-09-26 | BTC | +5,0% | −0,17% |
| 2025-09-26 | ETH | +4,3% | −0,31% |
| 2025-12-26 | BTC | +6,6% | +0,23% |
| 2025-12-26 | ETH | +6,0% | +0,11% |
| 2026-03-27 | BTC | +5,6% | +0,10% |
| 2026-03-27 | ETH | +3,7% | −0,26% |
| 2026-06-26 | BTC | +2,1% | −0,61% |
| 2026-06-26 | ETH | +2,2% | −0,59% |
| 2026-09-25 | BTC | +2,6% | −0,51% |
| 2026-09-25 | ETH | +0,2% | −0,99% |

## Come leggerlo
- **Carry delle valute:** fino al 2009 pagava (+6,6% l'anno, t 2,7, come negli studi); dal 2010 quasi niente (+1,1%). Con i tassi vicini a zero in quasi tutti i paesi per un decennio la differenza da incassare era piccola, e i crolli improvvisi delle valute ad alto tasso se la mangiavano.
- **Vendere put:** l'indice PUT ha reso meno di SPY (+8,0% contro +13,7% l'anno) con meno oscillazioni (9,6% contro 14,3%). Rispetto alla parte di mercato che si porta dietro (beta 0,58) non aggiunge niente: è come tenere poco più di metà in azioni e il resto in T-bill.
- **Base dei future cripto:** +4,2% l'anno sul capitale contro il 2,7% dei T-bill, bloccato all'entrata; per poco non passa (p 0,059). Rende meno del carry sul funding di v14 (+9,8%), che dal 2019 ha pagato di più.
