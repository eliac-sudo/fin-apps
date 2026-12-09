# Dove cercare un vantaggio: mercati nuovi e poco affollati

Ricerca del 9 dicembre 2026, chiesta dopo v10–v18: le strategie famose (video, deputati, premi classici, anomalie accademiche) non reggono più dopo la pubblicazione; hanno retto solo il funding su BTC ed ETH (v14) e sulle azioni di Hyperliquid (v16). Qui le idee nella stessa direzione, con le fonti e quanto si possono provare con dati gratuiti. **Nessuna è testata**: sono candidati.

## Le idee, in ordine di quanto conviene provarle

| # | Idea | Perché potrebbe esserci un vantaggio | Dati gratuiti | Da provare? |
|---|---|---|---|---|
| 1 | **Short sui perpetui appena quotati** (Hyperliquid, Binance) | Secondo BitMEX circa metà delle monete nuove fa il massimo il primo giorno; chi compra paga anche funding alto | Hyperliquid: elenco dei mercati e candele giornaliere dal lancio; Binance: candele e funding | sì, primo |
| 2 | **Differenza di funding tra exchange** sulla stessa moneta (Hyperliquid contro Binance, Bybit) | Gli exchange hanno trader diversi e regole diverse (funding orario o ogni 8 ore); nessuno studio misura quanto dura la differenza al netto dei costi | storico del funding pubblico su tutti e tre | sì |
| 3 | **Il fine settimana delle azioni su Hyperliquid** | Il perpetuo si muove il weekend e Wall Street no. Blockworks: il prezzo di domenica sera è più vicino all'apertura di lunedì del venerdì nel 78% dei casi. Domanda nostra: lunedì il titolo continua o torna indietro? | candele orarie `xyz` (da maggio) e aperture e chiusure Yahoo | sì |
| 4 | **Mercati di previsione: comprare i favoriti** | Su Kalshi i contratti a prezzo basso vincono molto meno del dovuto e quelli a prezzo alto di più (Bürgi, Deng e Whelan, oltre 300.000 contratti); su Polymarket l'effetto non si ripete nello studio più grande, tranne alcune categorie | API pubblica di Polymarket con lo storico dei prezzi | forse: serve un lavoro più lungo, e la legalità dall'Italia va verificata |
| 5 | Short prima degli sblocchi di token | Keyrock su 16.000 sblocchi: il prezzo scende già nei 30 giorni prima, più per gli sblocchi del team | il calendario degli sblocchi è quasi sempre a pagamento | no, per ora |
| 6 | Perpetui sulle società non quotate (SpaceX, OpenAI, Anthropic) | Prezzi senza un titolo vero dietro; funding spesso alto | storico del funding Hyperliquid | no: pochi mercati, rischio enorme (−45% su SpaceX, Anthropic e OpenAI dicono che i trasferimenti non autorizzati non valgono) |
| 7 | Azioni tokenizzate (xStocks) contro il titolo | Le differenze esistono ma sono piccole (pochi punti base) e si chiudono all'apertura | dati sparsi | no |
| 8 | Rendimenti fissi on-chain (Pendle, sUSDe) contro i T-bill | 5–6% contro circa il 4%, ma è lo stesso funding di v14 impacchettato, con in più il rischio del protocollo | DefiLlama | no: è già misurato da v14 |

## Fonti
- BitMEX, [Perp Listings on Top CEXs: The Top Signal?](https://www.bitmex.com/blog/2025q1-derivatives-report) (2025); Blockworks, [Coinbase and Binance listings may be bullish — but usually not for long](https://blockworks.co/news/major-exchange-listings-coinbase-binance).
- MDPI 2026, [studio sulla struttura del funding](https://www.mdpi.com/2227-7390/14/2/346): confronti sistematici tra exchange mancano; [Octav, funding su 9 DEX](https://octav.fi/blog/perp-funding-rates-dashboard.md); [Chainstack, arbitraggio del funding su Hyperliquid](https://docs.chainstack.com/docs/hyperliquid-funding-rate-arbitrage).
- Blockworks Research, [Weekend price discovery in 24/7 markets](https://app.blockworksresearch.com/research/hyperliquid-weekend-price-discovery-in-24-7-markets); Messari, [Price Discovery in Hyperliquid's Weekend Markets](https://messari.io/report/weekend-trading-evidence-of-price-discovery-in-hyperliquid-s-weekend-markets); una lettura contraria di febbraio 2026 su [HTX](https://www.htx.com/it-it/news/no-need-to-wait-for-mondays-open-hyperliquids-hip-3-is-becom-ZMFGmEzi/).
- Bürgi, Deng e Whelan, [Makers and Takers: The Economics of the Kalshi Prediction Market](https://www.ifo.de/en/cesifo/publications/2025/working-paper/makers-and-takers-economics-kalshi-prediction-market); [calibrazione su Polymarket](https://arxiv.org/html/2602.19520v1); [Polymarket meteo](https://arxiv.org/pdf/2610.13593).
- Keyrock, [From Locked to Liquidity: What 16,000+ Token Unlocks Teach Us](https://keyrock.com/from-locked-to-liquidity-what-16000-token-unlocks-teach-us/).
- The Block, [pre-IPO perps](https://www.theblock.co/post/401570/spacex-ipo-pre-ipo-perps-crypto); [Nasdaq su SpaceX e Hyperliquid](https://nasdaq.com/articles/can-you-really-buy-spacex-stock-hyperliquid-ipo).
- [Azioni tokenizzate, Mannheim 2026](https://madoc.bib.uni-mannheim.de/72419/1/1-s2.0-S1042443126000715-main.pdf); [WFE su Financial Magnates](https://www.financemagnates.com/forex/analysis/tokenized-stocks-still-follow-wall-street-prices-study-by-exchange-group-finds/).
- Pendle e Ethena: [CoinGecko](https://www.coingecko.com/learn/pendle-usde-fixed-term-markets), [Crypto Briefing](https://cryptobriefing.com/pendle-fixed-term-usde-markets-launch/).

## Come provarle
Come sempre: regole fissate prima su GitHub, test una volta sola, Holm, poi la prova sui dati futuri per ciò che regge. Le idee 1, 2 e 3 si possono fare con i dati che abbiamo o che sono gratuiti, in un test ciascuna (v19, v20, v21).
