# v16: incassare il funding sui perpetui di azioni di Hyperliquid

Eseguito una volta sola il 2026-12-09 con `python -m bzd.v16 storico --confirm`, sulla configurazione `config/setups_v16.json` (SHA-256 `edd50aee6209166bcd25c8b448ebad36a67db3816796f94ab95f8d5d013de5f2`) fissata prima in `docs/PREREGISTRAZIONE_v16.md`.

Posizione: short sul perpetuo `xyz` di Hyperliquid e long sullo stesso importo del titolo vero (dividendi compresi), riallineati a ogni chiusura di Wall Street. Capitale = importo × 1,25. Costi 0,3% l'anno. Il confronto è con i T-bill.

| | Settimane | Sopra i T-bill all'anno | t | p | Esito | Rende all'anno | di cui funding | di cui scarto prezzi | T-bill | Settimana peggiore |
|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|
| H1: Indice S&P 500: short xyz:SP500, long SPY | 29 | −2,24% | −3,49 | 0,999 | non supportata | +1,60% | +1,00% | +0,84% | +3,84% | −0,18% |
| H2: Paniere di tutte le azioni ed ETF USA | 30 | +6,23% | +4,20 | 0,000 | supportata | +9,94% | +8,17% | +2,00% | +3,71% | −0,08% |
| Nasdaq (descrittivo): Nasdaq: short xyz:XYZ100, long QQQ | 29 | +0,36% | +0,29 | 0,388 | – | +4,20% | +3,96% | +0,48% | +3,84% | −0,33% |

Il paniere ha 87 mercati, in media 70 attivi per settimana. Una settimana sopra i T-bill nel 90% dei casi.

## Per mercato (descrittivo, all'anno sul capitale)

| Mercato | Titolo | Dal | Funding | Scarto prezzi | Totale | T-bill | Scarto tipico al giorno |
|---|---|---|---:|---:|---:|---:|---:|
| SNDK | SNDK | 2026-05-18 | +7,7% | +107,7% | +115,1% | +3,9% | +0,06% |
| PANW | PANW | 2026-11-30 | +16,1% | +34,8% | +50,4% | +7,3% | +0,12% |
| BIRD | BIRD | 2026-05-12 | +20,9% | +22,6% | +43,2% | +3,9% | +0,61% |
| NCLD | NCLD | 2026-08-14 | +34,9% | −0,5% | +34,1% | +4,0% | +0,16% |
| UMC | UMC | 2026-10-14 | +30,4% | −5,4% | +24,8% | +4,2% | +0,55% |
| MUU | MUU | 2026-11-17 | +18,7% | +4,8% | +23,2% | +4,4% | +0,87% |
| KSTR | KSTR | 2026-09-23 | +25,0% | −1,6% | +23,2% | +4,1% | +0,25% |
| MAGS | MAGS | 2026-08-26 | +20,0% | +2,1% | +21,9% | +4,1% | +0,11% |
| TLT | TLT | 2026-09-25 | +15,4% | +4,1% | +19,3% | +4,1% | +0,07% |
| BMNR | BMNR | 2026-09-14 | +19,6% | −0,5% | +18,9% | +4,2% | +0,22% |
| ICE | ICE | 2026-11-06 | +16,1% | +0,3% | +16,2% | +4,3% | +0,25% |
| GME | GME | 2026-05-18 | +16,3% | −0,3% | +15,7% | +3,9% | +0,12% |
| LRCX | LRCX | 2026-10-14 | +18,7% | −3,0% | +15,5% | +4,2% | +0,27% |
| GEV | GEV | 2026-08-13 | +15,9% | −0,5% | +15,2% | +4,0% | +0,18% |
| TWST | TWST | 2026-10-14 | +18,1% | −3,8% | +14,0% | +4,2% | +0,50% |
| IREN | IREN | 2026-08-26 | +13,4% | +0,6% | +13,7% | +4,1% | +0,07% |
| ZM | ZM | 2026-05-14 | +13,2% | +0,7% | +13,7% | +3,9% | +0,13% |
| CVX | CVX | 2026-09-25 | +3,8% | +10,1% | +13,6% | +4,1% | +0,23% |
| GLW | GLW | 2026-10-14 | +11,3% | +2,2% | +13,3% | +4,2% | +0,26% |
| DRAM | DRAM | 2026-05-18 | +11,2% | +1,7% | +12,7% | +3,9% | +0,11% |
| QNT | QNT | 2026-06-05 | +10,4% | +2,5% | +12,7% | +3,9% | +0,16% |
| BB | BB | 2026-06-03 | +12,1% | +0,2% | +12,1% | +3,9% | +0,12% |
| XLE | XLE | 2026-05-13 | +10,0% | +2,1% | +11,8% | +3,9% | +0,11% |
| USAR | USAR | 2026-05-18 | +12,1% | −0,1% | +11,7% | +3,9% | +0,13% |
| NBIS | NBIS | 2026-06-17 | +11,1% | +0,0% | +10,9% | +3,9% | +0,05% |
| AAOI | AAOI | 2026-08-26 | +11,2% | −0,5% | +10,5% | +4,1% | +0,12% |
| QCOM | QCOM | 2026-06-30 | +8,5% | +2,1% | +10,4% | +3,9% | +0,08% |
| NET | NET | 2026-08-26 | +10,2% | +0,1% | +10,0% | +4,1% | +0,14% |
| SHAZ | SHAZ | 2026-07-14 | +9,1% | +1,1% | +10,0% | +4,0% | +0,14% |
| MRVL | MRVL | 2026-05-18 | +9,8% | +0,4% | +10,0% | +3,9% | +0,06% |
| NOW | NOW | 2026-06-12 | +10,5% | −0,3% | +10,0% | +3,9% | +0,11% |
| LLY | LLY | 2026-05-18 | +9,5% | +0,4% | +9,6% | +3,9% | +0,12% |
| BE | BE | 2026-06-30 | +9,2% | +0,6% | +9,6% | +3,9% | +0,09% |
| BABA | BABA | 2026-05-18 | +8,7% | +1,2% | +9,6% | +3,9% | +0,05% |
| NOK | NOK | 2026-06-23 | +9,7% | +0,1% | +9,5% | +3,9% | +0,15% |
| ASML | ASML | 2026-06-08 | +8,5% | +1,2% | +9,5% | +3,9% | +0,09% |
| CRCL | CRCL | 2026-05-18 | +9,4% | +0,3% | +9,5% | +3,9% | +0,07% |
| RKLB | RKLB | 2026-05-18 | +10,1% | −0,5% | +9,4% | +3,9% | +0,07% |
| LITE | LITE | 2026-05-18 | +9,5% | +0,1% | +9,3% | +3,9% | +0,07% |
| BOT | BOT | 2026-07-07 | +7,7% | +1,9% | +9,3% | +3,9% | +0,33% |
| MU | MU | 2026-05-18 | +9,2% | +0,4% | +9,3% | +3,9% | +0,06% |
| SOXL | SOXL | 2026-08-14 | +8,5% | +0,8% | +9,1% | +4,0% | +0,10% |
| SMH | SMH | 2026-06-23 | +10,1% | −0,8% | +9,0% | +3,9% | +0,11% |
| AVGO | AVGO | 2026-06-11 | +7,9% | +1,4% | +9,0% | +3,9% | +0,06% |
| ORCL | ORCL | 2026-05-18 | +8,0% | +0,9% | +8,7% | +3,9% | +0,08% |
| INTC | INTC | 2026-05-18 | +8,8% | −0,1% | +8,5% | +3,9% | +0,06% |
| XBI | XBI | 2026-09-04 | +8,6% | −0,0% | +8,4% | +4,1% | +0,22% |
| TSM | TSM | 2026-05-18 | +7,4% | +1,0% | +8,1% | +3,9% | +0,05% |
| NVDA | NVDA | 2026-05-18 | +7,4% | +1,0% | +8,1% | +3,9% | +0,05% |
| BX | BX | 2026-05-13 | +6,1% | +2,2% | +8,1% | +3,9% | +0,11% |
| HIMS | HIMS | 2026-05-18 | +7,9% | +0,2% | +7,9% | +3,9% | +0,10% |
| IBM | IBM | 2026-06-09 | +5,4% | +2,6% | +7,8% | +3,9% | +0,09% |
| HOOD | HOOD | 2026-05-18 | +8,1% | −0,0% | +7,8% | +3,9% | +0,05% |
| GOOGL | GOOGL | 2026-05-18 | +7,8% | +0,2% | +7,8% | +3,9% | +0,04% |
| RIVN | RIVN | 2026-05-14 | +7,6% | +0,2% | +7,6% | +3,9% | +0,16% |
| URNM | URNM | 2026-05-15 | +7,5% | +0,1% | +7,3% | +3,9% | +0,13% |
| META | META | 2026-05-18 | +6,8% | +0,5% | +7,1% | +3,9% | +0,03% |
| WDC | WDC | 2026-06-17 | +6,5% | +0,5% | +6,8% | +3,9% | +0,08% |
| EBAY | EBAY | 2026-05-13 | +5,5% | +1,3% | +6,6% | +3,9% | +0,15% |
| COIN | COIN | 2026-05-18 | +7,0% | −0,2% | +6,6% | +3,9% | +0,04% |
| NFLX | NFLX | 2026-05-18 | +6,8% | −0,1% | +6,5% | +3,9% | +0,06% |
| MSTR | MSTR | 2026-05-18 | +6,6% | +0,1% | +6,5% | +3,9% | +0,07% |
| CRWV | CRWV | 2026-05-18 | +6,8% | −0,1% | +6,4% | +3,9% | +0,07% |
| AMAT | AMAT | 2026-07-07 | +5,5% | +0,7% | +6,0% | +3,9% | +0,09% |
| MSFT | MSFT | 2026-05-18 | +5,2% | +0,9% | +5,9% | +3,9% | +0,04% |
| AMZN | AMZN | 2026-05-18 | +6,1% | −0,1% | +5,8% | +3,9% | +0,03% |
| TTWO | TTWO | 2026-11-17 | +5,2% | +0,9% | +5,8% | +4,4% | +0,09% |
| ARM | ARM | 2026-05-29 | +6,2% | −0,3% | +5,7% | +3,9% | +0,07% |
| EWZ | EWZ | 2026-05-18 | +4,5% | +1,1% | +5,4% | +3,9% | +0,09% |
| AMD | AMD | 2026-05-18 | +5,3% | +0,1% | +5,1% | +3,9% | +0,06% |
| EWY | EWY | 2026-05-18 | +5,0% | +0,3% | +5,0% | +3,9% | +0,05% |
| TSLA | TSLA | 2026-05-18 | +4,9% | +0,3% | +5,0% | +3,9% | +0,03% |
| EWJ | EWJ | 2026-05-13 | +4,0% | +0,8% | +4,6% | +3,9% | +0,06% |
| SNXX | SNXX | 2026-09-23 | +10,9% | −6,4% | +4,3% | +4,1% | +0,30% |
| XYZ100 | QQQ | 2026-05-18 | +4,0% | +0,5% | +4,3% | +3,9% | +0,03% |
| RDDT | RDDT | 2026-08-26 | +3,4% | +0,6% | +3,8% | +4,1% | +0,13% |
| PLTR | PLTR | 2026-05-18 | +3,3% | +0,3% | +3,4% | +3,9% | +0,05% |
| DELL | DELL | 2026-06-09 | +3,5% | +0,1% | +3,4% | +3,9% | +0,10% |
| COST | COST | 2026-05-18 | −0,8% | +4,3% | +3,3% | +3,9% | +0,08% |
| LYTE | LYTE | 2026-08-14 | +2,6% | −0,6% | +1,8% | +4,0% | +0,11% |
| SP500 | SPY | 2026-05-18 | +1,0% | +0,9% | +1,6% | +3,9% | +0,03% |
| MRNA | MRNA | 2026-08-27 | +1,8% | +0,0% | +1,6% | +4,1% | +0,07% |
| EWT | EWT | 2026-05-29 | +1,2% | +0,5% | +1,4% | +3,9% | +0,09% |
| KORU | KORU | 2026-08-13 | +3,1% | −1,8% | +1,1% | +4,0% | +0,12% |
| CRWD | CRWD | 2026-08-26 | +1,0% | +0,2% | +1,0% | +4,1% | +0,10% |
| STRC | STRC | 2026-06-30 | −9,0% | +9,0% | −0,2% | +3,9% | +0,09% |
| AAPL | AAPL | 2026-05-18 | −0,8% | +0,3% | −0,7% | +3,9% | +0,05% |
| DKNG | DKNG | 2026-05-12 | −0,8% | −0,3% | −1,3% | +3,9% | +0,22% |
| CBRS | CBRS | 2026-05-18 | −4,7% | −0,2% | −5,2% | +3,9% | +0,08% |

## Da sapere leggendo i numeri
- **Periodo corto.** Hyperliquid dà solo le ultime 5.000 candele orarie, quindi il test parte da metà maggio 2026 anche per i mercati nati prima: circa 29 settimane, tutte in un mercato nuovo.
- **SNDK il 20 novembre 2026:** in un giorno il titolo e il perpetuo divergono del 73%, quasi certamente un errore di dato o un'operazione sul capitale trattata diversamente dalle due fonti. Da solo spiega il +115% l'anno di SNDK. Controllo fatto dopo, solo come descrizione: togliendo da tutti i mercati i giorni con uno scarto sopra il 20%, il paniere rende comunque **+5,1% l'anno sopra i T-bill** (funding +8,2%, scarto prezzi +0,8%), t 5,6. Il risultato non dipende da quell'errore.
- **Da dove viene il guadagno:** quasi tutto dal funding. Sui perpetui di singole azioni il funding medio è stato circa il 10% l'anno sul nozionale, l'8,2% sul capitale; sull'S&P 500 appena l'1% (lì si mettono short in tanti, il funding scende), quindi H1 perde contro i T-bill.
- **Cosa non misura:** la liquidazione dello short in un rialzo violento di un singolo titolo (con il 25% di margine un +25% in un giorno chiude la posizione), il rischio della piattaforma, il costo di tenere soldi su due conti, le tasse. I prezzi sono presi a ogni chiusura di Wall Street: nel fine settimana il perpetuo continua a muoversi e il titolo no.
