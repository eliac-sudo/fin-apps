# v19: short sui perpetui appena quotati su Hyperliquid

Eseguito una volta sola il 2026-12-09 con `python -m bzd.v19 storico --confirm`, sulla configurazione `config/setups_v19.json` (SHA-256 `b34896a2eeedfe5535de45099fdedd730d6fb1a4a86d809a3e901bef5c00a300`) fissata prima in `docs/PREREGISTRAZIONE_v19.md`.

Regola: due giorni dopo la quotazione short sulla moneta nuova e long su BTC con lo stesso importo, per 30 giorni; funding incassato e pagato, costi 0,2%.

**118 quotazioni in 30 mesi: in media +14,5% a operazione, mediana +20,7%, in utile il 73%. Media dei mesi +15,1%, t +3.12, p 0.002: supportata.**

Senza la copertura con BTC (solo short) in media +10,5%. Movimento tipico della moneta nei 30 giorni −23,7%; funding netto in media −0,57%. Quotazioni poi chiuse da Hyperliquid: 25.

| Anno | Quotazioni | Media | In utile |
|---|---:|---:|---:|
| 2024 | 59 | +5,1% | 66% |
| 2025 | 51 | +25,7% | 80% |
| 2026 | 8 | +12,3% | 75% |

| Le 10 migliori | Quotata | Risultato | Moneta |
|---|---|---:|---:|
| ZEREBRO | 2025-01-02 | +92,1% | −89,9% |
| AI16Z | 2025-01-01 | +88,4% | −82,2% |
| BIO | 2025-01-03 | +79,6% | −76,9% |
| CHILLGUY | 2024-11-25 | +77,2% | −68,6% |
| SCR | 2024-10-09 | +76,4% | −50,5% |
| MET | 2025-10-10 | +71,3% | −74,7% |
| GRIFFAIN | 2025-01-02 | +69,4% | −68,5% |
| JELLY | 2025-01-30 | +68,5% | −79,2% |
| DOOD | 2025-05-09 | +66,6% | −61,6% |
| ZORA | 2025-04-23 | +66,2% | −56,4% |

| Le 10 peggiori | Quotata | Risultato | Moneta |
|---|---|---:|---:|
| NOT | 2024-05-16 | −100,0% | +188,6% |
| MORPHO | 2024-11-27 | −100,0% | +142,6% |
| IP | 2025-02-13 | −100,0% | +185,6% |
| HEMI | 2025-08-29 | −95,8% | +387,5% |
| AIXBT | 2024-12-20 | −94,6% | +138,7% |
| FARTCOIN | 2024-12-20 | −89,5% | +125,2% |
| SYRUP | 2025-05-07 | −85,0% | +85,5% |
| PNUT | 2024-11-11 | −84,7% | +182,5% |
| HYPE | 2024-12-05 | −71,1% | +76,4% |
| VIRTUAL | 2024-12-10 | −68,9% | +65,2% |

## Come leggerlo
Regge, ed è il risultato più forte finora fuori dal funding. Le monete nuove su Hyperliquid nel primo mese scendono rispetto a BTC (mediana −23,7%), e lo short coperto ha reso in media +14,5% a operazione, in utile 73 volte su 100, nei due terzi dei mesi. Non dipende da pochi casi: senza le 10 operazioni migliori la media resta +8,8%; tiene sia prima sia dopo giugno 2025 (+13,3% e +17,9%).

Il rischio è nella coda: 3 operazioni su 118 sono state liquidate (−100%) e il 12% ha perso più della metà (NOT, MORPHO, IP, HEMI, FARTCOIN). Con molte posizioni piccole questo si assorbe; con poche no.

Cosa il test non misura (calcoli fatti dopo, solo descrittivi): quanto si riesce davvero a vendere nei primi giorni, quando il mercato è sottile; se nell'elenco di Hyperliquid mancano mercati chiusi del tutto. Per questo serve una prova sui dati futuri, con una regola fissata prima, prima di metterci soldi.
