# Hyperliquid: HLP, carry sistematico, margine di portafoglio

Esplorazione del 9 dicembre 2026, **non pre-registrata**: numeri da leggere come descrizione, non come test. Non è consulenza finanziaria.

## Le regole di Hyperliquid che contano (documentazione ufficiale, letta il 9 dicembre 2026)
- **Funding:** pagato ogni ora; contiene una parte fissa di interesse, 0,01% ogni 8 ore (circa 11% l'anno), che va a chi è short quando il premio del perpetuo è vicino a zero. Per questo tanti perpetui mostrano esattamente +11% l'anno e il carry su Hyperliquid rende circa il doppio di Binance (v14). Tetto 0,5% l'ora. [funding](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/funding)
- **Margine di portafoglio:** spot e perpetui nello stesso conto, con perdite e guadagni che si compensano. Come garanzia valgono solo **HYPE, BTC, USDC e USDT** (BTC con LTV 0,5, HYPE 0,65). Serve un conto sopra 10.000 $ o 5 milioni di volume, sotto 25 milioni; tetto 200 BTC per utente. **Non rende immuni dalla liquidazione:** nell'esempio ufficiale, con BTC spot e short sul perpetuo, a 150k prende in prestito USDC contro il BTC, a 200k bisogna ridurre la posizione o si viene liquidati sul prestito. [portfolio margin](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/portfolio-margin)
- **Perpetui HIP-3 (oro, azioni `xyz:`):** entrano nel margine di portafoglio, ma su Hyperliquid non hanno uno spot da tenere contro: uno short lì è una scommessa sulla direzione, non un carry.
- **HLP:** il vault della piattaforma fa market making e liquidazioni; i depositanti dividono il risultato; i soldi restano bloccati 4 giorni dall'ultimo deposito. [protocol vaults](https://hyperliquid.gitbook.io/hyperliquid-docs/hypercore/vaults/protocol-vaults)

## HLP, la storia (API `vaultDetails`, un punto ogni ~13 giorni)
Dal settembre 2023: **+33% l'anno composto**, il 10% dei periodi in perdita, il peggiore −4,4% (dicembre 2023), calo massimo −5,8%, correlazione con BTC −0,09. Ma cala: 2024 +79%, 2025 +19%, 2026 +9,9%; il rendimento annuo dichiarato oggi è 4,2%. I punti ogni due settimane nascondono i cali dentro il periodo: con JELLY (26 marzo 2025) HLP è arrivato a circa −12 milioni non realizzati, poi i validatori hanno chiuso il mercato a un prezzo che l'ha riportato in utile; il 12 marzo 2025 una liquidazione di una balena è costata circa 4 milioni ([The Block](https://www.theblock.co/news/markets/2025-03-12-hype-drop-hlp-vault-loss-hyperliquid-whale-liquidation-345866), [Cointelegraph](https://cointelegraph.com/news/timeline-jelly-token-exploit-hyperliquid)). Il rischio vero è la piattaforma stessa.

## Carry sistematico sui perpetui (funding orario dal gennaio 2024, `scripts/research/hl_carry.py`)
Short sul perpetuo coperto da spot, capitale = nozionale × 1,25, 0,2% di costi a ogni cambio di moneta. Universo: i 25 perpetui con più open interest **oggi** (quindi con il vantaggio di chi sa chi è sopravvissuto). Il funding ha memoria: la classifica di una settimana somiglia a quella dopo (correlazione di rango +0,58).

| | All'anno | Settimana peggiore | 2024 | 2025 | 2026 |
|---|---:|---:|---:|---:|---:|
| BTC sempre | +10,6% | −0,06% | +19% | +8% | +4% |
| HYPE sempre (da novembre 2024) | +14,8% | −0,14% | | +17% | +7% |
| **BTC + HYPE, margine di portafoglio** | **+13,3%** | **0,00%** | +20% | +13% | +6% |
| Tutti, peso uguale | +9,3% | −0,22% | +18% | +5% | +5% |
| Le 3 con funding più alto | +14,7% | −0,61% | +26% | +8% | +10% |
| Le 5 con funding più alto | +13,3% | −0,27% | +25% | +8% | +7% |

Seguire le monete con più funding non rende molto più di BTC + HYPE, e porta rischi che la tabella non vede: il funding è alto proprio sulle monete che salgono di colpo, lo spot di quelle monete non c'è su Hyperliquid (la copertura sta su un altro exchange, senza compensazione del margine) e lo short può essere liquidato in un rialzo violento. BTC + HYPE è l'unica versione che si può tenere tutta in un conto con margine di portafoglio. HYPE però è la moneta di Hyperliquid: se la piattaforma ha un problema, perdono valore insieme la garanzia e il posto dove è tenuta.

## Letteratura e trader asiatici
- **Kimchi premium:** il prezzo coreano di BTC sopra quello globale; torna indietro solo sopra una soglia, livello di lungo periodo +1,24% (Seo e altri 2024), legato ai controlli sui capitali e usato da arbitraggisti cinesi tramite istituzioni coreane (Lee e altri 2022). Non accessibile senza un conto in won.
- **Corea:** il gregge è più forte nei mercati in calo (Choi e altri 2021); le emozioni nella chat di un grande exchange coreano anticipano il rendimento dell'ora dopo (Chae e altri 2025). Dati che non abbiamo.
- **BNF (Takashi Kotegawa):** comprava le azioni giapponesi molto sotto la media a 25 giorni (scarto del 20–35% nel 2001–02); lui stesso diceva che la regola da sola non bastava e si era indebolita già nel 2004. Nessun test indipendente pubblicato. È parente di «posizione bassa → long», la lettura che è andata più vicina a reggere in v7.
- **Fondi asiatici:** l'arbitraggio sul funding è la strategia neutrale più usata e ormai affollata: tra giugno e luglio 2026 il funding medio dei perpetui cripto principali era circa 2,8% l'anno, quello dei perpetui su asset tradizionali circa 12,6% ([1Token](https://blog.1token.tech/crypto-fund-101-funding-fee-arbitrage-strategy/), [BitMEX](https://www.bitmex.com/blog/crypto-carry-trade-death)).

## Chi vince in classifica continua a vincere? (9 dicembre 2026, dati raccolti da noi, non pre-registrata)
Le fotografie giornaliere della classifica di Hyperliquid (`data/hl_wallets/leaderboard`, conti con almeno 100.000 $) permettono di guardare in avanti: si ordinano i conti per guadagno dell'ultimo mese sul capitale e si misura quanto guadagnano dopo (variazione del guadagno totale, che non conta depositi e prelievi).

| Dal 7 novembre al 9 dicembre | Conti ritrovati | Mediana dopo | In utile |
|---|---:|---:|---:|
| 20% peggiore del mese prima | 2.217 | −23% | 20% |
| 20% centrale | 2.429 | −24% | 2% |
| 20% migliore del mese prima | 1.159 | +12% | 65% |
| I 50 che hanno guadagnato di più nel mese | 46 | +21% | 87% |
| I 150 migliori di sempre | 144 | −24% | 26% |

Dal 23 novembre il quadro è lo stesso, più piccolo (20% migliore +2,8%, gli altri gruppi in perdita). Sembra che i vincenti del mese continuino a vincere, ma non si può concludere:
- è un mese solo, con BTC giù di circa il 27%: chi aveva vinto nel mese prima era probabilmente short e il mercato ha continuato a scendere. È direzione del mercato, non per forza bravura;
- il 60% dei conti del gruppo migliore non è più in classifica il 9 dicembre (contro il 16–28% degli altri gruppi): hanno ritirato i soldi, o sono scesi sotto la soglia, e non sappiamo come sono andati;
- i migliori di sempre hanno perso: vincere a lungo non protegge.

Per separare la bravura dalla direzione servono mesi con il mercato in salita e in discesa. Le fotografie si raccolgono ogni giorno: una prova sui dati futuri si può fissare adesso.
