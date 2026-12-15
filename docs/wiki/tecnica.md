---
title: Analisi tecnica
kind: calcolo
status: descrive, non testato
brief: Trend, reset, supporti e resistenze e 40 indicatori classici calcolati dal codice su 4h, 1g, 3g, 1s e 1M, con una tabella che ordina i mercati per indicatore e l'analista tecnico AI.
code: bzd/technicals.py#analyze, bzd/indicators.py#extended, bzd/technicals.py#trend_of, bzd/technicals.py#pick_levels, bzd/technicals.py#find_reset, bzd/indicators.py#rsi
feeds: zone, alert-telegram, app, piano
tab: tecnica
---
## In breve
- **Trend**: rialzo se il prezzo è sopra la media a 20 e questa sopra quella a 50; ribasso al contrario; altrimenti laterale (`bzd/technicals.py#trend_of`).
- **Reset**: RSI in ipervenduto mentre il trend di fondo sale, o in ipercomprato mentre scende (`bzd/technicals.py#find_reset`). Va su Telegram.
- **Livelli**: massimi e minimi che si ripetono alla stessa quota. Larghezza e ampiezza minima usano l'ATR mediano, così una candela violenta non sposta niente; un livello settimanale resta alla stessa quota sul giornaliero (`bzd/technicals.py#pick_levels`).

## Indicatori
Dal 15 dicembre 2026 ogni timeframe ha 40 indicatori (`bzd/indicators.py#extended`), con i parametri standard dei siti di grafici. Trend: distanze dalle medie, SMA 50 contro 200, ADX e DI, Aroon, nuvola di Ichimoku, SAR parabolico, Supertrend, media di Hull, retta di regressione e suo R², canale di Donchian, distanza dai massimi e minimi dell'anno. Momentum: RSI, stocastico, stocastico dell'RSI, Williams %R, CCI, MACD, PPO, variazioni a 10 e 60 barre, Awesome Oscillator, Ultimate Oscillator, TRIX, TSI. Volatilità: ATR, volatilità storica, posizione e larghezza delle bande di Bollinger, canale di Keltner, squeeze. Volumi, solo dove il volume è vero (non sulle valute): OBV, Money Flow Index, Chaikin Money Flow, volume relativo. Si ricalcolano solo quando cambia l'ultima barra. Il pannello del mercato li mostra tutti con la lettura classica in parole; la tabella «Indicatori a confronto» li divide in gruppi e ordina i mercati su quello che clicchi, come gli screener di TradingView.

Il timeframe a 3 giorni (dal 15 dicembre 2026, per l'analista) prende i livelli da settimanale e mensile ma non ne passa ai timeframe più veloci (`bzd/technicals.py#pool_for`), così i livelli del giornaliero e delle 4 ore, usati da piano e alert, non cambiano.

L'[[analista]] tecnico AI disegna sul grafico: ogni sabato da solo sui mercati principali, gli altri a richiesta.

## Quanto fidarsi
Nessuna di queste letture è testata come segnale. I livelli servono al [[piano]] per proporre stop e obiettivi.
