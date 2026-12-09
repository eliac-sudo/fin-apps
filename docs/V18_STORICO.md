# v18: due anomalie accademiche, dopo gli studi

Eseguito una volta sola il 2026-12-09 con `python -m bzd.v18 storico --confirm`, sulla configurazione `config/setups_v18.json` (SHA-256 `7ab74324e3858b7abb918f325832354232a8ceb82b383bb38e3d82348832a0de`) fissata prima in `docs/PREREGISTRAZIONE_v18.md`. Holm su due ipotesi, alpha 0,05.

| | Periodo | Misura | Valore | t | p | Esito |
|---|---|---|---:|---:|---:|---|
| H1 Momentum di trend tra classi di asset (Moskowitz, Ooi e Pedersen 2012) | 203 mesi dal 2010 | rendimento all'anno | +1,68% | +1,56 | 0,061 | non supportata |
| H2 Effetto di fine mese sull'S&P 500 (McConnell e Xu 2008) | 2006–2026 | giorno di fine mese meno giorno normale | +0,013% | +0,32 | 0,375 | non supportata |

## H1, momentum di trend

16 ETF di azioni, bond, materie prime e valute; long se l'ultimo anno è andato meglio dei T-bill, short se peggio, con il peso scelto per avere il 10% di volatilità per asset. Dal 2010: +1,68% l'anno sopra i T-bill, volatilità +4,4%, mese peggiore −3,61%, mesi positivi 53%, correlazione con SPY +0,03.

Prima del 2010, con meno ETF (dal 1994-02-28, solo descrittivo): +4,69% l'anno.

| Anno | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Rendimento | +2,3% | +1,7% | +1,7% | +7,7% | +5,7% | +4,5% | −6,3% | +5,3% | −3,4% | +2,7% | −0,4% | +1,0% | +6,2% | −5,1% | −1,0% | +3,2% | +2,8% |

## H2, effetto di fine mese

SPY in media +0,059% al giorno nell'ultimo giorno del mese e nei primi tre (1004 giorni), +0,046% negli altri (4256). Stando in SPY solo in quei giorni (T-bill negli altri) +3,99% l'anno, contro +10,86% tenendolo sempre; quei giorni, circa il 19% del tempo, danno il 24% del guadagno.

## Come leggerlo
- **Momentum di trend:** dal 2010 +1,7% l'anno sopra i T-bill con il 4,4% di volatilità, non legato alla borsa (correlazione 0,03). Per poco non passa (p 0,061). Prima del 2010, con meno ETF, faceva +4,7%. È la stessa storia dei premi di v17: c'è ancora qualcosa, ma molto meno che negli studi, e con i costi veri dei future o degli ETF short sarebbe ancora meno.
- **Fine mese:** è sparito. I quattro giorni di fine mese rendono poco più degli altri (+0,059% contro +0,046% al giorno, t 0,32), e stando in borsa solo in quei giorni si fa +4,0% l'anno contro +10,9% tenendo sempre SPY.
