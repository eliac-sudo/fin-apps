# Pre-registrazione v22: short sulle monete appena quotate sui futures di Binance

Scritta il 9 dicembre 2026, prima di calcolare qualsiasi rendimento. Configurazione: `config/setups_v22.json`, SHA-256 `f6bc8b0da8db8e55c4ba337606e2fe74f329925c610364e9b9427e489e00c043`. Il codice (`bzd/v22.py`) si rifiuta di partire se lo SHA non è scritto qui, e gira una volta sola.

## Perché
v19 regge su Hyperliquid (+14,5% a operazione), ma Hyperliquid ormai quota circa una moneta al mese: la prova sui dati futuri potrebbe durare fino al 2028. Binance ne quota molte di più. L'utente ha anche notato che negli ultimi anni le monete del launchpad di Binance sono andate male.

## La regola
La stessa di v19, sui futures USDT-M di Binance: due giorni dopo la quotazione short sulla moneta nuova e long su BTCUSDT con lo stesso importo, per 30 giorni; funding di Binance incassato e pagato, costi 0,2%; la perdita si ferma al −100%. Dati dall'archivio pubblico data.binance.vision, comprese le monete poi tolte. Esclusi azioni, materie prime, indici, pre-market e stablecoin.

## Le ipotesi
- **H1:** quotazioni dal gennaio 2021 all'ottobre 2026.
- **H2:** quotazioni dal gennaio 2024 all'ottobre 2026, lo stesso periodo di v19.

Media per mese di quotazione, t-test a una coda; correzione di Holm sulle due, alpha 0,05; sotto 12 mesi «non informativa».

## Cosa conta come risultato
Se regge, la stessa regola va in prova sui dati futuri di Binance, dove con più quotazioni la risposta arriva in mesi invece che in anni. Il test non misura la liquidità vera nei primi giorni.

## Emendamento del 9 dicembre 2026: la prova sui dati futuri
Scritto dopo aver visto il risultato storico (regge: +12,5% a operazione dal 2021, ma +5,2% nel 2026), prima che esista qualsiasi quotazione del periodo di prova. Configurazione: `config/setups_v22_futuro.json`, SHA-256 `78bc7c0b0690674c554ce8ab17af224c12ebf8b0dfa57b544661c06badf806e9`. Solo sulla carta.

- **Cosa:** la stessa regola sulle monete quotate sui futures di Binance dal 10 dicembre 2026, comprese quelle poi tolte.
- **Test:** media per settimana di quotazione, t-test a una coda; sotto 15 settimane lo sguardo non è informativo.
- **Due sguardi:** il 10 luglio 2027 sulle quotazioni fino al 31 maggio, con soglia severa (p ≤ 0,005, così guardare prima non gonfia i falsi positivi); se non basta, giudizio finale il 10 gennaio 2028 sulle quotazioni fino al 30 novembre 2027 (p ≤ 0,048).
- **Prima del giudizio:** `python -m bzd.v22 stato` mostra solo quante monete nuove sono state quotate, mai prezzi o rendimenti.
