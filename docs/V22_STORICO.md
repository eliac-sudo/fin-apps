# v22: short sulle monete appena quotate sui futures di Binance

Eseguito una volta sola il 2026-12-09 con `python -m bzd.v22 storico --confirm`, sulla configurazione `config/setups_v22.json` (SHA-256 `f6bc8b0da8db8e55c4ba337606e2fe74f329925c610364e9b9427e489e00c043`) fissata prima in `docs/PREREGISTRAZIONE_v22.md`. Holm su due ipotesi, alpha 0,05.

Regola (la stessa di v19): due giorni dopo la quotazione short sulla moneta nuova e long su BTCUSDT con lo stesso importo, per 30 giorni; funding incassato e pagato, costi 0,2%.

| | Quotazioni | Mesi | Media a operazione | Mediana | In utile | Media dei mesi | t | p | Esito |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| H1 Binance, quotazioni 2021-2026 | 600 | 67 | +12,5% | +21,0% | 74% | +11,9% | +5,17 | 0,000 | supportata |
| H2 Binance, quotazioni 2024-2026 | 423 | 34 | +13,5% | +22,3% | 73% | +12,0% | +3,76 | 0,000 | supportata |

Dal 2021: senza copertura (solo short) +9,5%; movimento tipico della moneta nei 30 giorni −20,8%; funding netto −2,16%. Liquidate 11, perdite oltre metà 10%. Senza le 10 migliori +11,3%. Mesi in utile 76%. Quotazioni nel 2026: 5,2 al mese.

| Anno | Quotazioni | Media | In utile |
|---|---:|---:|---:|
| 2021 | 56 | +7,6% | 71% |
| 2022 | 24 | +11,0% | 79% |
| 2023 | 97 | +11,4% | 77% |
| 2024 | 131 | +14,1% | 75% |
| 2025 | 240 | +15,0% | 74% |
| 2026 | 52 | +5,2% | 63% |

| Le 10 migliori | Quotata | Risultato | Moneta |
|---|---|---:|---:|
| SWARMSUSDT | 2025-01-07 | +92,4% | −88,2% |
| ZEREBROUSDT | 2025-01-02 | +92,0% | −89,9% |
| BANUSDT | 2024-11-18 | +90,8% | −79,5% |
| ALCHUSDT | 2025-01-07 | +87,9% | −84,7% |
| MUBARAKUSDT | 2025-03-17 | +86,0% | −82,6% |
| AI16ZUSDT | 2025-01-02 | +81,7% | −80,3% |
| BIOUSDT | 2025-01-03 | +80,0% | −76,8% |
| AVAAIUSDT | 2025-01-17 | +78,6% | −85,5% |
| BRUSDT | 2025-03-21 | +78,4% | −73,9% |
| SXTUSDT | 2025-05-02 | +77,3% | −67,5% |

| Le 10 peggiori | Quotata | Risultato | Moneta |
|---|---|---:|---:|
| AIAUSDT | 2025-09-18 | −100,0% | +164,8% |
| AIOUSDT | 2025-08-13 | −100,0% | +112,6% |
| BEATUSDT | 2025-11-12 | −100,0% | +407,0% |
| COAIUSDT | 2025-09-25 | −100,0% | +3072,3% |
| FOLKSUSDT | 2025-11-06 | −100,0% | +176,7% |
| GASUSDT | 2023-10-25 | −100,0% | +193,7% |
| GMTUSDT | 2022-03-15 | −100,0% | +314,4% |
| HUSDT | 2025-06-25 | −100,0% | +146,3% |
| IPUSDT | 2025-02-13 | −100,0% | +185,8% |
| MUSDT | 2025-07-07 | −100,0% | +127,3% |

## Come leggerlo
Regge, e conferma v19 su un mercato molto più grande: 600 quotazioni in 67 mesi, +12,5% a operazione, in utile 3 volte su 4, in utile 3 mesi su 4. Non dipende da pochi casi (senza le 10 migliori +11,3%) e tiene ogni anno dal 2021. L'utente aveva ragione sul fatto che le monete nuove di Binance negli ultimi anni sono andate male: nei 30 giorni dopo la quotazione la moneta tipica perde il 21%. Il test prende tutte le quotazioni dei futures, non solo quelle del launchpad.

Due cautele. Il 2026 è più debole (+5,2%, in utile il 63%): il vantaggio potrebbe stare calando ora che è noto. E le code sono pesanti: 11 operazioni su 600 liquidate, una su dieci sotto −50% (COAI è salita del 3.072% in 30 giorni). Con poche posizioni grandi una sola di queste cancella mesi di guadagni; servono molte posizioni piccole.

Il test non misura i costi veri dei primi giorni, quando il libro è sottile e il funding può diventare molto negativo per chi è short. Per questo la regola va in prova sui dati futuri prima di metterci soldi.
