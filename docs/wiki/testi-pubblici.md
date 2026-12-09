---
title: Notizie e social
kind: fonte
status: testo di terzi, non fidato
brief: Feed di notizie, GDELT, Google News, Reddit, Bluesky, Mastodon, Lemmy, Farcaster, Hacker News, YouTube, 4chan, canali Telegram pubblici, tendenze Google; più numeri sull'attenzione (CoinGecko, Binance, Wikipedia).
code: bzd/jobs.py#news_jobs, bzd/jobs.py#social_jobs, bzd/jobs.py#attention_jobs, bzd/jobs.py#YOUTUBE, bzd/texts.py#parse_lemmy, bzd/texts.py#parse_farcaster, bzd/texts.py#parse_hn, bzd/jobs.py#SOCIAL_KEEP_DAYS, bzd/telegram.py#backfill
data: data/raw/news_coindesk, data/raw/soc_reddit_bitcoin_new, data/raw/trends_google_us, data/telegram
feeds: recorder, telegram-storico
---
## In breve
Solo fonti gratuite e leggibili senza login: niente API di X (vedi [[regole]]). Sono il materiale del [[sentiment]] e del contesto che gli [[agenti-alert]] leggono.

## Cosa prendiamo
- Notizie: CoinDesk, Cointelegraph, Decrypt, The Block, Blockworks, The Defiant, MarketWatch, WSJ Markets, Investing.com, OilPrice, ZeroHedge, SEC, CFTC, BCE, Fed, GDELT, Google News per tema.
- Social: Reddit (post e commenti, 17 gruppi), Bluesky, Mastodon, Lemmy, Farcaster, Hacker News, 4chan /biz/.
- YouTube: i titoli dei video di 10 grandi canali di finanza (Bloomberg, CNBC, Yahoo Finance, Coin Bureau, Benjamin Cowen...), dai loro feed pubblici.
- Attenzione e posizioni (numeri, non testi): monete di tendenza su CoinGecko, rapporto long/short di tutti i conti e dei trader migliori su Binance, visite giornaliere a pagine Wikipedia come «Bitcoin» o «Recession».
- Telegram: canali pubblici tramite `t.me/s/`, anche all'indietro ([[telegram-storico]]).

## Quanto fidarsi
Ogni testo è trattato come dato, mai come istruzione (`bzd/texts.py`). Reddit e gran parte di Telegram si cancellano dopo 35 giorni, per questo il [[sentiment]] tiene i conteggi dei giorni chiusi in un file suo.
