# v14: il funding dei perpetui cripto, sulla storia

Eseguito una volta sola il 2026-12-09 con `python -m bzd.v14 storico --confirm`, sulla configurazione `config/setups_v14.json` (SHA-256 `ad7fbe3b85a748300a16719581732604ae77073bf6aea011669e8d66f6075767`) fissata prima in `docs/PREREGISTRAZIONE_v14.md`.

| | Ipotesi | Casi | Medio | t | p | Esito |
|---|---|---:|---:|---:|---:|---|
| H1 | Cash and carry BTC + ETH, oltre il T-bill (al mese) | 84 mesi | +0,580% | +4,28 | 0,000 | supportata |
| H2 | ETH, funding molto negativo → long 24 ore, oltre il normale | 359 | −0,05% | −0,20 | 0,581 | non supportata |

## H1, cash and carry

Mesi 2019-12 → 2026-11. Sul capitale (nozionale più 25% di margine), con i costi: **+9,84% l'anno**, contro +2,87% dei T-bill: +6,97% l'anno in più. Mese peggiore −0,49% (2022-09); mesi in perdita 6%; calo massimo rispetto ai T-bill −2,07%.

| Anno | Carry | T-bill |
|---|---:|---:|
| 2019 | +0,40% | +0,13% |
| 2020 | +17,73% | +0,36% |
| 2021 | +27,10% | +0,05% |
| 2022 | +1,82% | +2,02% |
| 2023 | +6,29% | +5,07% |
| 2024 | +9,82% | +4,97% |
| 2025 | +3,86% | +4,07% |
| 2026 | +1,82% | +3,43% |

Da soli, all'anno sul capitale: BTC +9,00%, ETH +10,68%. Con il funding di Hyperliquid (41 mesi dal 2023): +11,31% l'anno.

## H2, funding molto negativo

ETH: 359 eventi, rendimento a 24 ore +0,04% (netto −0,06%) contro +0,089% di un regolamento qualsiasi; vinti 55%.

| Descrittivo | Eventi | Oltre il normale | Grezzo | Netto | t |
|---|---:|---:|---:|---:|---:|
| BTC (replica del lavoro) | 401 | +0,31% | +0,37% | +0,27% | +1,80 |
| Altre 7 monete | 2696 | +0,03% | +0,10% | −0,00% | +0,24 |
| Funding molto positivo → short, BTC + ETH | 493 | −0,08% | −0,15% | −0,25% | −0,41 |
