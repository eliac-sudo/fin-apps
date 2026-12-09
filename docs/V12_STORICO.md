# v12: dopo un crollo cripto oltre 3σ, sulla storia

Eseguito con `python -m bzd.v12 storico --confirm` il 2026-12-09, sulla configurazione `config/setups_v12.json` (SHA-256 `ca5b610d628777f78750a9e7c6f915167488d27ad920c580b08e342942eb4f45`) fissata in `docs/PREREGISTRAZIONE_v12.md`. Dati fino al 2026-12-08. La stessa regola era già stata eseguita una volta nella sessione del 9 dicembre 2026, con lo stesso risultato.

Evento: un giorno sotto −3σ (σ dei 30 giorni prima). Short alla chiusura, uscita dopo 5 giorni, costi 0,10%, un trade alla volta per moneta.

| | Monete | Eventi | Short a 5 giorni, medio netto | Mediana | Vinti | t | Esito |
|---|---|---:|---:|---:|---:|---:|---|
| P | ETH + SOL | 41 | +6,05% | +4,09% | 66% | +2,37 | supportata |
| secondario | BNB, XRP, DOGE, ADA, AVAX, LINK | 125 | +1,81% | +0,80% | 54% | +2,04 | descrittivo |

## Moneta per moneta

| Moneta | Dal | Eventi | Short medio | Vinti | Short in un giorno qualsiasi |
|---|---|---:|---:|---:|---:|
| ETH | 2019-11-27 | 24 | +4,73% | 62% | −0,54% |
| SOL | 2020-09-14 | 17 | +7,91% | 71% | −0,76% |
| BNB | 2020-02-10 | 22 | +0,07% | 41% | −0,67% |
| XRP | 2020-01-06 | 27 | +2,36% | 59% | −0,35% |
| DOGE | 2020-07-10 | 20 | +0,62% | 65% | −0,66% |
| ADA | 2020-01-31 | 19 | +1,43% | 37% | −0,26% |
| AVAX | 2020-09-23 | 19 | +4,15% | 74% | −0,15% |
| LINK | 2020-01-17 | 18 | +2,35% | 50% | −0,30% |
| BTC (riferimento) | 2019-09-08 | 30 | +3,50% | 57% | −0,38% |

## Quanto è indipendente da BTC

Dei 166 crolli delle 8 alt, 110 cadono nello stesso giorno di un crollo oltre 3σ di BTC: lì lo short rende +4,65%. Negli altri 56 rende −0,67% (t −0,37). L'effetto c'è solo quando crolla tutto il mercato.

## Quanto dipende da pochi episodi

I 3 mesi migliori (2022-11, 2026-01, 2020-03) fanno il 73% del guadagno di ETH + SOL. Senza di loro: 35 eventi, +1,94%, t +1,06. Con una media per mese: 28 mesi, +4,97%, t +1,80.

## ETH al minuto con la regola di BTC

2021-01-01 → 2026-10-31: take profit a 1σ di rientro, stop a 1σ oltre, uscita dopo 5 giorni. 23 trade: comprare il rientro −1,42% (t −2,14), seguire il ribasso +1,22%.

## Come leggerlo

Il test principale passa, ma è in gran parte la ripetizione degli stessi crolli di tutto il mercato già visti su BTC, e regge su pochi episodi. Vale come filtro (dopo un crollo di tutto il mercato, non comprare subito), non come strategia short da sola.
