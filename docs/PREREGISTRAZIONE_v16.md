# Pre-registrazione v16: il funding sui perpetui di azioni di Hyperliquid

Scritta il 9 dicembre 2026, prima di scaricare i dati. Configurazione: `config/setups_v16.json`, SHA-256 `edd50aee6209166bcd25c8b448ebad36a67db3816796f94ab95f8d5d013de5f2`. Il codice (`bzd/v16.py`) si rifiuta di partire se lo SHA non è scritto qui, e gira una volta sola.

## La domanda
Hyperliquid ha un mercato (`xyz`) di perpetui su azioni, ETF e indici USA. Chi è short su quei perpetui incassa il funding. Se si tiene lo short e si compra lo stesso importo del titolo vero da un broker, il prezzo si annulla e resta il funding: rende più dei T-bill?

**Cosa si sapeva prima, per trasparenza.** L'esplorazione del 9 dicembre (`docs/ESPLORAZIONE_HL.md`) citava circa il 12,6% l'anno di funding sui perpetui di asset tradizionali nell'estate 2026. Prima di fissare le regole è stata guardata solo la fotografia di oggi: quasi tutti i perpetui di azioni pagano il 5,5% l'anno, la parte fissa di interesse del mercato `xyz`; e il T-bill a 3 mesi è al 4,26%. Nessuno storico di funding, prezzi o rendimenti è stato calcolato.

## La regola
- Short sul perpetuo e long sullo stesso importo del titolo (dividendi reinvestiti), riallineati a ogni chiusura di Wall Street. Capitale = importo × 1,25 (il titolo più il 25% di margine).
- Rendimento di ogni giorno di borsa: funding incassato tra una chiusura e l'altra, più la differenza tra il rendimento del titolo e quello del perpetuo, diviso 1,25, meno lo 0,3% l'anno di costi.
- Prezzo del perpetuo: la chiusura della candela oraria che finisce alle 16:00 di New York.
- Si confronta con il T-bill degli stessi giorni (noto il giorno prima). Si somma per settimana.
- Ogni mercato parte dall'ottavo giorno di funding (i primi giorni dopo il lancio sono saltati) e finisce il 4 dicembre 2026.

## I mercati
- **Indici:** xyz:SP500 contro SPY; xyz:XYZ100 contro QQQ (solo descrittivo).
- **Azioni ed ETF:** tutti gli altri mercati `xyz`, anche quelli chiusi, il cui nome è un titolo USA su Yahoo (azione o ETF), tranne materie prime, valute, indici esteri, società non quotate e titoli asiatici (elenco nella configurazione). GOLD, CL e HO sono esclusi anche perché su Yahoo sono altre società.
- Un mercato con uno scarto tipico tra titolo e perpetuo sopra il 2% al giorno è tolto come abbinamento sbagliato, e viene elencato.

## Le ipotesi
- **H1:** short xyz:SP500 e long SPY rende più dei T-bill.
- **H2:** il paniere a peso uguale di tutte le azioni ed ETF USA rende più dei T-bill.

Per ciascuna: t-test a una coda sull'eccesso settimanale (ipotesi nulla: media ≤ 0); Holm su H1 e H2, alpha 0,05; sotto 20 settimane «non informativa».

## Cosa conta come risultato
Anche se regge, è un rendimento passato di meno di un anno, in un mercato nuovo: servirebbe una prova sui dati futuri prima di metterci soldi. Il test non misura il rischio della piattaforma, la liquidazione dello short in un rialzo violento né il costo di tenere i soldi su due conti (broker ed exchange).
