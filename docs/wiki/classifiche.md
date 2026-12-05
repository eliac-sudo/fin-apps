---
title: Classifiche e on chain
kind: uscita
status: ogni 4 ore sul server, gratis
brief: Le 50 azioni USA, le 20 cripto e i 20 altri asset saliti di più da inizio anno, e lo stato on chain: dominance, DeFi, DEX, commissioni, stablecoin, rendimenti e rete Bitcoin.
code: bzd/classifiche.py#stocks, bzd/classifiche.py#crypto, bzd/classifiche.py#year_open, bzd/classifiche.py#others, bzd/classifiche.py#dominance, bzd/classifiche.py#defi, bzd/classifiche.py#overview, bzd/classifiche.py#stables, bzd/classifiche.py#yields, bzd/classifiche.py#bitcoin, bzd/classifiche.py#collect
data: data/classifiche
feeds: app
fresh: 4 ore
---
## Come funziona
Dal 5 dicembre 2026 il timer `bzd-classifiche` lancia `python -m bzd.classifiche aggiorna` ogni 4 ore e l'[[app]] lo mostra nella scheda Classifiche, nel menu «Altro».
1. `bzd/classifiche.py#stocks` prende dall'elenco del Nasdaq tutte le società quotate negli USA sopra 2 miliardi di dollari (circa 2.000, senza warrant e privilegiate) e chiede a Yahoo la variazione da inizio anno, 20 titoli per chiamata.
2. `bzd/classifiche.py#crypto` prende le 250 cripto più grandi da CoinGecko, toglie le stablecoin e legge il prezzo del 1° gennaio da Binance, poi Bybit, poi OKX (`bzd/classifiche.py#year_open`). Lo stesso ticker può essere un altro token su un altro exchange: il dato vale solo se il prezzo di oggi su quell'exchange è entro il 10% di quello di CoinGecko.
3. `bzd/classifiche.py#others` fa lo stesso su circa 90 indici, materie prime, valute, bond ed ETF di settori, temi e paesi.
4. On chain: `bzd/classifiche.py#dominance` (CoinGecko: quota di BTC, ETH, stablecoin e del resto; salvata a ogni giro, così le variazioni si accumulano), `bzd/classifiche.py#defi` (DefiLlama: soldi depositati per chain e protocollo), `bzd/classifiche.py#overview` (volumi dei DEX e commissioni), `bzd/classifiche.py#stables`, `bzd/classifiche.py#yields` (i rendimenti dei pool di stablecoin più grandi) e `bzd/classifiche.py#bitcoin` (mempool.space: hashrate, difficoltà, commissioni).
5. `bzd/classifiche.py#collect` tiene il dato precedente di una parte se la sua fonte non risponde, e lo scrive nella pagina.

## Limiti
Descrive il passato e non fa previsioni. Le cripto nate dopo il 1° gennaio, o non quotate su quei tre exchange, restano fuori dalla classifica dell'anno. I derivati di DefiLlama sono a pagamento e mancano. Le variazioni della dominance partono dal 5 dicembre 2026.
